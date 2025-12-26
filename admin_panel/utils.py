"""
Utility functions for admin panel.
"""

from django.conf import settings
from django.utils import timezone
from .models import ActivityLog, LowStockAlert
from products.models import Product
import logging

logger = logging.getLogger(__name__)


def log_activity(user, activity_type, title, description, object_type=None, object_id=None, 
                 old_values=None, new_values=None, metadata=None, severity='info'):
    """
    Log an activity for audit trail.
    
    Args:
        user: User who performed the action
        activity_type: Type of activity (from ActivityLog.ACTIVITY_TYPES)
        title: Short title for the activity
        description: Detailed description
        object_type: Model name (e.g., 'Product', 'Order')
        object_id: ID of the affected object
        old_values: Dictionary of old values (for updates)
        new_values: Dictionary of new values (for updates)
        metadata: Additional metadata
        severity: Severity level ('info', 'success', 'warning', 'error')
    """
    try:
        ActivityLog.objects.create(
            user=user,
            type=activity_type,
            severity=severity,
            title=title,
            description=description,
            object_type=object_type,
            object_id=object_id,
            old_values=old_values or {},
            new_values=new_values or {},
            metadata=metadata or {}
        )
    except Exception as e:
        logger.error(f"Failed to log activity: {e}")


def check_low_stock(product, threshold=None):
    """
    Check if product has low stock and create alert if needed.
    
    Args:
        product: Product instance
        threshold: Stock threshold (defaults to LOW_STOCK_THRESHOLD setting)
    """
    if threshold is None:
        threshold = getattr(settings, 'LOW_STOCK_THRESHOLD', 10)
    
    total_stock = product.total_stock
    
    if total_stock < threshold:
        # Check if alert already exists and is unresolved
        existing_alert = LowStockAlert.objects.filter(
            product=product,
            resolved=False
        ).first()
        
        if not existing_alert:
            # Create new alert
            LowStockAlert.objects.create(
                product=product,
                threshold=threshold,
                current_stock=total_stock
            )
            
            # Log activity
            log_activity(
                user=None,  # System-generated
                activity_type='product_stock_changed',
                title=f'Low Stock Alert: {product.name}',
                description=f'Product {product.name} has low stock ({total_stock} units)',
                object_type='Product',
                object_id=product.id,
                severity='warning',
                metadata={'stock': total_stock, 'threshold': threshold}
            )
            
            # Send notification
            send_low_stock_notification(product, total_stock, threshold)
    else:
        # Resolve existing alerts if stock is now above threshold
        LowStockAlert.objects.filter(
            product=product,
            resolved=False
        ).update(
            resolved=True,
            resolved_at=timezone.now()
        )


def send_low_stock_notification(product, current_stock, threshold):
    """
    Send low stock notification (email/Slack).
    
    Args:
        product: Product instance
        current_stock: Current stock level
        threshold: Stock threshold
    """
    try:
        # Email notification
        if hasattr(settings, 'LOW_STOCK_EMAIL_ENABLED') and settings.LOW_STOCK_EMAIL_ENABLED:
            from django.core.mail import send_mail
            
            subject = f'Low Stock Alert: {product.name}'
            message = f'''
Product: {product.name}
Current Stock: {current_stock}
Threshold: {threshold}
SKU: {product.id}
Category: {product.category.name}

Please restock this product soon.
            '''
            
            recipient_list = getattr(settings, 'LOW_STOCK_EMAIL_RECIPIENTS', [])
            if recipient_list:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=recipient_list,
                    fail_silently=True
                )
        
        # Slack notification (if configured)
        if hasattr(settings, 'SLACK_WEBHOOK_URL') and settings.SLACK_WEBHOOK_URL:
            import requests
            
            payload = {
                'text': f'⚠️ Low Stock Alert: {product.name}',
                'blocks': [
                    {
                        'type': 'section',
                        'text': {
                            'type': 'mrkdwn',
                            'text': f'*Low Stock Alert*\n*Product:* {product.name}\n*Current Stock:* {current_stock}\n*Threshold:* {threshold}'
                        }
                    }
                ]
            }
            
            requests.post(settings.SLACK_WEBHOOK_URL, json=payload, timeout=5)
        
        # Mark alert as notified
        LowStockAlert.objects.filter(
            product=product,
            resolved=False,
            notified=False
        ).update(
            notified=True,
            notified_at=timezone.now()
        )
        
    except Exception as e:
        logger.error(f"Failed to send low stock notification: {e}")


def optimize_image(image_file, max_width=1200, quality=85):
    """
    Optimize and compress image, generate WebP version.
    
    Args:
        image_file: Django UploadedFile or file path
        max_width: Maximum width for resizing (default: 1200px)
        quality: JPEG quality (1-100, default: 85)
    
    Returns:
        Tuple of (optimized_image_file, webp_image_file) as ContentFile objects
        Returns (None, None) if optimization fails
    """
    try:
        from PIL import Image
        from io import BytesIO
        from django.core.files.base import ContentFile
        
        # Open image - handle both UploadedFile and file path
        if hasattr(image_file, 'read'):
            # Django UploadedFile
            image_file.seek(0)  # Reset file pointer
            img = Image.open(image_file)
            original_format = img.format
        else:
            # File path
            img = Image.open(image_file)
            original_format = img.format
        
        # Convert to RGB if necessary (for JPEG compatibility)
        if img.mode in ('RGBA', 'LA', 'P'):
            # Create white background
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            if img.mode == 'RGBA':
                background.paste(img, mask=img.split()[-1])  # Use alpha channel as mask
            else:
                background.paste(img)
            img = background
        elif img.mode not in ('RGB', 'L'):
            img = img.convert('RGB')
        
        # Resize if too large (maintain aspect ratio)
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
        
        # Save optimized JPEG
        output_jpeg = BytesIO()
        img.save(output_jpeg, format='JPEG', quality=quality, optimize=True)
        output_jpeg.seek(0)
        
        # Create ContentFile for optimized JPEG
        jpeg_file = ContentFile(output_jpeg.read())
        output_jpeg.close()
        
        # Save WebP version (optional, for future use)
        output_webp = BytesIO()
        try:
            img.save(output_webp, format='WEBP', quality=quality, method=6)
            output_webp.seek(0)
            webp_file = ContentFile(output_webp.read())
            output_webp.close()
        except Exception as e:
            logger.warning(f"WebP conversion failed: {e}")
            webp_file = None
        
        return jpeg_file, webp_file
        
    except ImportError:
        logger.warning("PIL/Pillow not installed. Image optimization skipped.")
        return None, None
    except Exception as e:
        logger.error(f"Failed to optimize image: {e}", exc_info=True)
        return None, None


def batch_process_images(product, image_files):
    """
    Batch process multiple images for a product.
    
    Args:
        product: Product instance
        image_files: List of image files
    
    Returns:
        List of processed image URLs
    """
    processed_urls = []
    
    for image_file in image_files:
        optimized_jpeg, optimized_webp = optimize_image(image_file)
        
        if optimized_jpeg:
            # Save optimized images
            from products.models import ProductImage
            
            # Save JPEG
            jpeg_name = f"{product.slug}_{len(processed_urls)}.jpg"
            product_image = ProductImage.objects.create(
                product=product,
                image=optimized_jpeg,
                alt_text=product.name,
                is_primary=(len(processed_urls) == 0)
            )
            processed_urls.append(product_image.image.url)
            
            # Optionally save WebP version
            # (You might want to store WebP separately or use a CDN)
    
    return processed_urls


def validate_image_file(image_file, max_size_mb=10):
    """
    Validate uploaded image file.
    
    Args:
        image_file: Django UploadedFile
        max_size_mb: Maximum file size in MB (default: 10MB)
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check file size
    max_size_bytes = max_size_mb * 1024 * 1024
    if image_file.size > max_size_bytes:
        return False, f'Image size exceeds {max_size_mb}MB limit'
    
    # Check file type
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp', 'image/gif']
    if image_file.content_type not in allowed_types:
        return False, f'Invalid file type. Allowed types: {", ".join(allowed_types)}'
    
    # Check file extension
    import os
    ext = os.path.splitext(image_file.name)[1].lower()
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.gif']
    if ext not in allowed_extensions:
        return False, f'Invalid file extension. Allowed extensions: {", ".join(allowed_extensions)}'
    
    return True, None


def process_product_image(product, image_file, is_primary=True):
    """
    Process and save a single product image.
    
    This function:
    1. Validates the image file
    2. Optimizes the image (resize, compress)
    3. Creates a ProductImage instance
    4. Sets as primary if specified
    
    Args:
        product: Product instance
        image_file: Django UploadedFile
        is_primary: Whether this should be the primary image (default: True)
    
    Returns:
        ProductImage instance
    
    Raises:
        ValueError: If image validation fails
        Exception: If image processing fails
    """
    from products.models import ProductImage
    
    # Validate image
    is_valid, error_msg = validate_image_file(image_file)
    if not is_valid:
        raise ValueError(error_msg)
    
    # Optimize image
    optimized_jpeg, optimized_webp = optimize_image(image_file)
    
    if not optimized_jpeg:
        # If optimization fails, save original (with validation)
        logger.warning(f"Image optimization failed for {image_file.name}, saving original")
        product_image = ProductImage.objects.create(
            product=product,
            image=image_file,
            alt_text=product.name,
            is_primary=is_primary,
            order=0
        )
    else:
        # Save optimized image
        # Generate unique filename
        import os
        from django.utils.text import slugify
        ext = '.jpg'  # Always use .jpg for optimized images
        filename = f"{product.slug}_{product.id}{ext}"
        
        # Set the name on the ContentFile
        optimized_jpeg.name = filename
        
        # Create ProductImage with optimized image
        product_image = ProductImage.objects.create(
            product=product,
            image=optimized_jpeg,
            alt_text=product.name,
            is_primary=is_primary,
            order=0
        )
    
    # If this is primary, unset other primary images
    if is_primary:
        ProductImage.objects.filter(
            product=product
        ).exclude(id=product_image.id).update(is_primary=False)
    
    # Update product.images JSONField with URL (for backward compatibility)
    image_url = product_image.image.url
    if image_url not in product.images:
        product.images.append(image_url)
        product.save(update_fields=['images'])
    
    logger.info(f"Successfully processed image for product {product.id}: {product_image.image.name}")
    return product_image
