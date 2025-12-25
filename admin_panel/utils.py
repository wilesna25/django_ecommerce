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
        max_width: Maximum width for resizing
        quality: JPEG quality (1-100)
    
    Returns:
        Tuple of (optimized_image_path, webp_image_path)
    """
    try:
        from PIL import Image
        import os
        from io import BytesIO
        from django.core.files.base import ContentFile
        
        # Open image
        if hasattr(image_file, 'read'):
            img = Image.open(image_file)
        else:
            img = Image.open(image_file)
        
        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = background
        
        # Resize if too large
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
        
        # Save optimized JPEG
        output_jpeg = BytesIO()
        img.save(output_jpeg, format='JPEG', quality=quality, optimize=True)
        output_jpeg.seek(0)
        
        # Save WebP version
        output_webp = BytesIO()
        img.save(output_webp, format='WEBP', quality=quality, method=6)
        output_webp.seek(0)
        
        return output_jpeg, output_webp
        
    except ImportError:
        logger.warning("PIL/Pillow not installed. Image optimization skipped.")
        return None, None
    except Exception as e:
        logger.error(f"Failed to optimize image: {e}")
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

