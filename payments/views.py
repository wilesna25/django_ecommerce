"""
Views for payments app.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.db import transaction
from django.conf import settings
from decimal import Decimal
import json
import logging

from .services import MercadoPagoService, PaymentConfigurationError, PaymentServiceError
from .validators import PaymentConfigurationValidator
from .models import Payment, WebhookLog
from orders.models import Order
from orders.services import OrderService

logger = logging.getLogger(__name__)


@login_required
@require_http_methods(["GET", "POST"])
def create_payment_preference(request, order_id):
    """Create MercadoPago payment preference for an order."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Check if order is already paid
    if order.is_paid:
        messages.info(request, 'This order is already paid.')
        return redirect('orders:detail', order_id=order.id)
    
    # Validate order has items
    if not order.items or len(order.items) == 0:
        messages.error(request, 'Order has no items. Cannot process payment.')
        logger.warning(f"Order {order.order_number} has no items")
        return redirect('orders:detail', order_id=order.id)
    
    try:
        # Check if payment service is configured using validator
        validator = PaymentConfigurationValidator()
        if not validator.is_configured():
            error_details = validator.get_configuration_status()
            error_msg = (
                'Payment service is not configured. '
                'Please contact support or try again later.'
            )
            messages.error(request, error_msg)
            logger.error(
                f"Payment service not configured. Errors: {error_details.get('errors')}"
            )
            return redirect('orders:detail', order_id=order.id)
        
        # Initialize payment service (will validate configuration)
        service = MercadoPagoService(validate_config=True)
        base_url = settings.APP_URL
        
        if not base_url:
            logger.warning("APP_URL not configured, using request.build_absolute_uri")
            base_url = request.build_absolute_uri('/')[:-1]  # Remove trailing slash
        
        # Create preference
        preference = service.create_preference(
            order=order,
            items=order.items,
            base_url=base_url
        )
        
        # Save preference ID to order (for tracking)
        order.payment_id = preference.get('id', '')
        order.save(update_fields=['payment_id', 'updated_at'])
        
        # Redirect to MercadoPago checkout
        init_point = preference.get('init_point')
        if init_point:
            return redirect(init_point)
        else:
            messages.error(request, 'Error creating payment. Please try again.')
            logger.error(f"Preference created but no init_point: {preference}")
            return redirect('orders:detail', order_id=order.id)
            
    except PaymentConfigurationError as e:
        # Configuration errors - payment service not properly configured
        error_msg = str(e)
        logger.error(f"Payment configuration error: {error_msg}")
        messages.error(
            request,
            'Payment service is not configured. Please contact support.'
        )
        return redirect('orders:detail', order_id=order.id)
    except PaymentServiceError as e:
        # Payment service errors
        error_msg = str(e)
        logger.error(
            f"Payment service error for order {order.order_number}: {error_msg}",
            exc_info=True
        )
        messages.error(
            request,
            'Error processing payment. Please try again or contact support if the problem persists.'
        )
        return redirect('orders:detail', order_id=order.id)
    except ValueError as e:
        # Input validation errors
        error_msg = str(e)
        logger.error(f"Validation error creating payment preference: {error_msg}")
        messages.error(request, f'Invalid request: {error_msg}')
        return redirect('orders:detail', order_id=order.id)
    except Exception as e:
        # Unexpected errors
        error_msg = str(e)
        logger.error(
            f"Unexpected error creating payment preference for order {order.order_number}: {error_msg}",
            exc_info=True
        )
        messages.error(
            request,
            'An unexpected error occurred. Please try again or contact support if the problem persists.'
        )
        return redirect('orders:detail', order_id=order.id)


@login_required
@require_http_methods(["GET"])
def payment_success(request, order_id):
    """Handle successful payment return from MercadoPago."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Get payment status from MercadoPago
    payment_id = request.GET.get('payment_id')
    status = request.GET.get('status')
    
    if payment_id and status == 'approved':
        try:
            service = MercadoPagoService()
            payment_data = service.get_payment(payment_id)
            
            if payment_data:
                # Map payment status to order status
                order_status = service.map_payment_status(payment_data.get('status'))
                
                # Update order
                with transaction.atomic():
                    order.status = order_status
                    order.payment_id = payment_id
                    order.payment_method = payment_data.get('payment_type_id', '')
                    order.save(update_fields=['status', 'payment_id', 'payment_method', 'updated_at'])
                    
                    # Create payment record
                    Payment.objects.get_or_create(
                        payment_id=payment_id,
                        defaults={
                            'order': order,
                            'status': payment_data.get('status'),
                            'amount': Decimal(str(payment_data.get('transaction_amount', 0))),
                            'currency': payment_data.get('currency_id', 'ARS'),
                            'payment_method': payment_data.get('payment_type_id', ''),
                            'raw_data': payment_data,
                        }
                    )
                
                messages.success(request, 'Payment successful! Your order is being processed.')
            else:
                messages.warning(request, 'Payment approved but could not verify details. Please contact support.')
                
        except Exception as e:
            logger.error(f"Error processing payment success: {str(e)}")
            messages.error(request, 'Error verifying payment. Please contact support.')
    
    context = {
        'order': order,
    }
    
    return render(request, 'payments/success.html', context)


@login_required
@require_http_methods(["GET"])
def payment_failure(request, order_id):
    """Handle failed payment return from MercadoPago."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    status = request.GET.get('status', 'rejected')
    
    context = {
        'order': order,
        'status': status,
    }
    
    return render(request, 'payments/failure.html', context)


@login_required
@require_http_methods(["GET"])
def payment_pending(request, order_id):
    """Handle pending payment return from MercadoPago."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    payment_id = request.GET.get('payment_id')
    status = request.GET.get('status')
    
    if payment_id:
        try:
            service = MercadoPagoService()
            payment_data = service.get_payment(payment_id)
            
            if payment_data:
                order_status = service.map_payment_status(payment_data.get('status'))
                
                with transaction.atomic():
                    order.status = order_status
                    order.payment_id = payment_id
                    order.save(update_fields=['status', 'payment_id', 'updated_at'])
                    
                    Payment.objects.get_or_create(
                        payment_id=payment_id,
                        defaults={
                            'order': order,
                            'status': payment_data.get('status'),
                            'amount': Decimal(str(payment_data.get('transaction_amount', 0))),
                            'currency': payment_data.get('currency_id', 'ARS'),
                            'raw_data': payment_data,
                        }
                    )
        except Exception as e:
            logger.error(f"Error processing pending payment: {str(e)}")
    
    context = {
        'order': order,
    }
    
    return render(request, 'payments/pending.html', context)


@csrf_exempt
@require_http_methods(["POST"])
def mercadopago_webhook(request):
    """
    Handle MercadoPago webhook notifications.
    
    This endpoint receives notifications from MercadoPago about payment status changes.
    """
    try:
        # Log webhook request
        body = request.body.decode('utf-8')
        data = json.loads(body)
        
        event_type = data.get('type')
        data_id = data.get('data', {}).get('id')
        
        # Log webhook
        webhook_log = WebhookLog.objects.create(
            event_type=event_type,
            payload=data,
            processed=False,
        )
        
        # Verify webhook signature (optional but recommended)
        x_signature = request.headers.get('X-Signature', '')
        x_request_id = request.headers.get('X-Request-Id', '')
        
        if settings.MERCADOPAGO_WEBHOOK_SECRET:
            is_valid = MercadoPagoService.verify_webhook_signature(
                x_signature=x_signature,
                request_id=x_request_id,
                data_id=str(data_id) if data_id else '',
                secret=settings.MERCADOPAGO_WEBHOOK_SECRET
            )
            
            if not is_valid:
                webhook_log.error_message = "Invalid webhook signature"
                webhook_log.save()
                logger.warning(f"Invalid webhook signature for event {event_type}")
                return HttpResponse(status=400)
        
        # Process webhook based on event type
        service = MercadoPagoService()
        
        if event_type == 'payment':
            # Payment status changed
            payment_data = service.get_payment(data_id)
            
            if payment_data:
                external_reference = payment_data.get('external_reference')
                
                if external_reference:
                    try:
                        order = Order.objects.get(order_number=external_reference)
                        
                        # Map payment status to order status
                        order_status = service.map_payment_status(payment_data.get('status'))
                        
                        with transaction.atomic():
                            # Update order
                            old_status = order.status
                            order.status = order_status
                            order.payment_id = str(data_id)
                            order.payment_method = payment_data.get('payment_type_id', '')
                            
                            # Update shipped/delivered dates if applicable
                            if order_status == 'shipped' and not order.shipped_at:
                                from django.utils import timezone
                                order.shipped_at = timezone.now()
                            
                            order.save()
                            
                            # Create or update payment record
                            payment, created = Payment.objects.get_or_create(
                                payment_id=str(data_id),
                                defaults={
                                    'order': order,
                                    'status': payment_data.get('status'),
                                    'amount': Decimal(str(payment_data.get('transaction_amount', 0))),
                                    'currency': payment_data.get('currency_id', 'ARS'),
                                    'payment_method': payment_data.get('payment_type_id', ''),
                                    'raw_data': payment_data,
                                }
                            )
                            
                            if not created:
                                payment.status = payment_data.get('status')
                                payment.raw_data = payment_data
                                payment.save()
                            
                            # Mark webhook as processed
                            webhook_log.processed = True
                            webhook_log.save()
                            
                            logger.info(f"Order {external_reference} updated from {old_status} to {order_status}")
                            
                    except Order.DoesNotExist:
                        webhook_log.error_message = f"Order not found: {external_reference}"
                        webhook_log.save()
                        logger.warning(f"Order not found for external_reference: {external_reference}")
                    except Exception as e:
                        webhook_log.error_message = str(e)
                        webhook_log.save()
                        logger.error(f"Error processing payment webhook: {str(e)}")
        
        elif event_type == 'merchant_order':
            # Merchant order updated
            merchant_order_data = service.get_merchant_order(data_id)
            
            if merchant_order_data:
                external_reference = merchant_order_data.get('external_reference')
                
                if external_reference:
                    try:
                        order = Order.objects.get(order_number=external_reference)
                        
                        # Process merchant order updates if needed
                        # This is typically handled via payment webhooks, but merchant_order
                        # can provide additional information
                        
                        webhook_log.processed = True
                        webhook_log.save()
                        
                    except Order.DoesNotExist:
                        webhook_log.error_message = f"Order not found: {external_reference}"
                        webhook_log.save()
        
        # Return 200 to acknowledge receipt
        return HttpResponse(status=200)
        
    except json.JSONDecodeError:
        logger.error("Invalid JSON in webhook payload")
        return HttpResponse(status=400)
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        return HttpResponse(status=500)

