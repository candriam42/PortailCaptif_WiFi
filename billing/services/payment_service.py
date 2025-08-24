"""
Payment Service for Captive Portal.

This module provides services for payment processing.

TODO:
- Implement payment processing
- Add payment validation
- Implement payment receipt generation
- Add payment status updates
- Implement integration with payment gateways
"""

"""
Payment Service for Captive Portal.

This module provides services for payment processing, including
payment creation, validation, and processing. It handles payment
workflows for subscriptions and other billable items.
"""

import logging
import uuid
from typing import Dict, Tuple, Optional, Union, List, Any

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from billing.models import Payment, Subscription, Plan
from accounts.models import User
from audit.services.audit_service import AuditService
from notifications.services.email_notification_service import EmailNotificationService

logger = logging.getLogger('captive_portal')


class PaymentService:
    """
    Service for payment processing.
    
    This service handles all payment-related functionality including
    payment creation, processing, and validation. It ensures that
    payments are properly recorded and processed.
    """
    
    # Payment gateway configurations can be added here
    # For now, we'll use a simple mock implementation
    
    @classmethod
    @transaction.atomic
    def create_payment(cls, user_id: int, subscription_id: Optional[int] = None,
                      amount: Optional[float] = None, currency: str = 'USD',
                      payment_method: str = 'credit_card', payment_data: Optional[Dict[str, Any]] = None,
                      created_by: Optional[User] = None, ip_address: Optional[str] = None) -> Tuple[bool, Union[Payment, str]]:
        """
        Create a new payment.
        
        Args:
            user_id: ID of the user making the payment
            subscription_id: Optional ID of the subscription being paid for
            amount: Payment amount (required if subscription_id not provided)
            currency: Payment currency (default: USD)
            payment_method: Payment method (default: credit_card)
            payment_data: Additional payment data
            created_by: User creating the payment (for admin-created payments)
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if payment creation successful)
                - Payment object if successful, error message if failed
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Get subscription if provided
            subscription = None
            if subscription_id:
                try:
                    subscription = Subscription.objects.get(id=subscription_id)
                    
                    # Validate subscription belongs to user
                    if subscription.user.id != user.id:
                        return False, _("Subscription does not belong to this user.")
                    
                    # Use subscription plan price if amount not provided
                    if amount is None:
                        amount = float(subscription.plan.price)
                        
                except Subscription.DoesNotExist:
                    return False, _("Subscription not found.")
            
            # Validate amount
            if amount is None:
                return False, _("Payment amount is required.")
                
            if amount <= 0:
                return False, _("Payment amount must be positive.")
            
            # Validate payment method
            valid_methods = dict(Payment.PAYMENT_METHOD_CHOICES).keys()
            if payment_method not in valid_methods:
                valid_methods_str = ', '.join(valid_methods)
                return False, _("Invalid payment method. Must be one of: %(valid_methods)s") % {'valid_methods': valid_methods_str}
            
            # Validate currency
            valid_currencies = dict(Payment.CURRENCY_CHOICES).keys()
            if currency not in valid_currencies:
                valid_currencies_str = ', '.join(valid_currencies)
                return False, _("Invalid currency. Must be one of: %(valid_currencies)s") % {'valid_currencies': valid_currencies_str}
            
            # Create the payment
            payment = Payment.objects.create(
                user=user,
                subscription=subscription,
                amount=amount,
                currency=currency,
                payment_method=payment_method,
                status=Payment.STATUS_PENDING,
                payment_data=payment_data or {}
            )
            
            # Log the payment creation
            actor = created_by if created_by else user
            AuditService.record_data_modification(
                user=actor,
                action='payment_creation',
                resource_type='payment',
                resource_id=str(payment.id),
                ip_address=ip_address,
                details={
                    "amount": str(amount),
                    "currency": currency,
                    "payment_method": payment_method,
                    "subscription_id": subscription_id
                }
            )
            
            return True, payment
            
        except Exception as e:
            logger.error(f"Payment creation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while creating the payment. Please try again.")
    
    @classmethod
    @transaction.atomic
    def process_payment(cls, payment_id: int, payment_data: Optional[Dict[str, Any]] = None,
                       ip_address: Optional[str] = None) -> Tuple[bool, Union[Payment, str]]:
        """
        Process a payment.
        
        Args:
            payment_id: ID of the payment to process
            payment_data: Additional payment data from payment processor
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if payment processing successful)
                - Payment object if successful, error message if failed
        """
        try:
            # Check if payment exists
            try:
                payment = Payment.objects.get(id=payment_id)
            except Payment.DoesNotExist:
                return False, _("Payment not found.")
            
            # Check if payment is in a processable state
            if payment.status != Payment.STATUS_PENDING:
                return False, _("Payment cannot be processed because it is in '%(status)s' state.") % {'status': payment.get_status_display()}
            
            # In a real implementation, this would integrate with a payment gateway
            # For now, we'll simulate a successful payment
            
            # Generate a transaction ID
            transaction_id = f"TXN-{uuid.uuid4().hex[:16].upper()}"
            
            # Update payment data
            if payment_data:
                if not payment.payment_data:
                    payment.payment_data = {}
                    
                payment.payment_data.update(payment_data)
            
            # Mark payment as completed
            payment.status = Payment.STATUS_COMPLETED
            payment.transaction_id = transaction_id
            payment.save()
            
            # Log the payment processing
            AuditService.record_data_modification(
                user=payment.user,
                action='payment_processing',
                resource_type='payment',
                resource_id=str(payment.id),
                ip_address=ip_address,
                details={
                    "transaction_id": transaction_id,
                    "status": payment.status
                }
            )
            
            # If payment is for a subscription, ensure subscription is active
            if payment.subscription:
                subscription = payment.subscription
                
                # Activate subscription if it's not already active
                if not subscription.is_active or subscription.status != Subscription.STATUS_ACTIVE:
                    subscription.is_active = True
                    subscription.status = Subscription.STATUS_ACTIVE
                    subscription.save()
                    
                    # Log the subscription activation
                    AuditService.record_data_modification(
                        user=payment.user,
                        action='subscription_activation',
                        resource_type='subscription',
                        resource_id=str(subscription.id),
                        ip_address=ip_address,
                        details={"payment_id": payment.id}
                    )
            
            # Send payment confirmation email
            EmailNotificationService.send_payment_confirmation(
                user=payment.user,
                payment=payment
            )
            
            return True, payment
            
        except Exception as e:
            logger.error(f"Payment processing error: {str(e)}", exc_info=True)
            return False, _("An error occurred while processing the payment. Please try again.")
    
    @classmethod
    @transaction.atomic
    def refund_payment(cls, payment_id: int, reason: str, refunded_by: User,
                      ip_address: Optional[str] = None) -> Tuple[bool, Union[Payment, str]]:
        """
        Refund a payment.
        
        Args:
            payment_id: ID of the payment to refund
            reason: Reason for the refund
            refunded_by: User issuing the refund
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if refund successful)
                - Payment object if successful, error message if failed
        """
        try:
            # Check if payment exists
            try:
                payment = Payment.objects.get(id=payment_id)
            except Payment.DoesNotExist:
                return False, _("Payment not found.")
            
            # Check permissions
            is_admin = refunded_by.is_superuser or (refunded_by.role and refunded_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can issue refunds.")
            
            # Check if payment can be refunded
            if payment.status != Payment.STATUS_COMPLETED:
                return False, _("Only completed payments can be refunded.")
            
            # Validate reason
            if not reason:
                return False, _("Refund reason is required.")
            
            # In a real implementation, this would integrate with a payment gateway
            # For now, we'll simulate a successful refund
            
            # Update payment data for refund
            if not payment.payment_data:
                payment.payment_data = {}
                
            payment.payment_data['refund'] = {
                'date': timezone.now().isoformat(),
                'by': refunded_by.email
            }
            
            # Mark payment as refunded
            payment.status = Payment.STATUS_REFUNDED
            payment.refund_reason = reason
            payment.save()
            
            # Log the payment refund
            AuditService.record_data_modification(
                user=refunded_by,
                action='payment_refund',
                resource_type='payment',
                resource_id=str(payment.id),
                ip_address=ip_address,
                details={
                    "reason": reason,
                    "amount": str(payment.amount),
                    "transaction_id": payment.transaction_id
                }
            )
            
            # If payment is for a subscription, cancel the subscription
            if payment.subscription:
                subscription = payment.subscription
                
                # Only cancel active subscriptions
                if subscription.is_active:
                    subscription.is_active = False
                    subscription.status = Subscription.STATUS_CANCELLED
                    subscription.save()
                    
                    # Log the subscription cancellation
                    AuditService.record_data_modification(
                        user=refunded_by,
                        action='subscription_cancellation',
                        resource_type='subscription',
                        resource_id=str(subscription.id),
                        ip_address=ip_address,
                        details={"reason": "payment_refunded"}
                    )
            
            # Send refund notification email
            EmailNotificationService.send_payment_refund(
                user=payment.user,
                payment=payment,
                refund_reason=reason
            )
            
            return True, payment
            
        except Exception as e:
            logger.error(f"Payment refund error: {str(e)}", exc_info=True)
            return False, _("An error occurred while refunding the payment. Please try again.")
    
    @classmethod
    def get_user_payments(cls, user_id: int) -> List[Payment]:
        """
        Get all payments for a user.
        
        Args:
            user_id: ID of the user to get payments for
            
        Returns:
            List of user's payments
        """
        try:
            return Payment.objects.filter(user_id=user_id).order_by('-created_at')
        except Exception as e:
            logger.error(f"Error getting user payments: {str(e)}", exc_info=True)
            return []
    
    @classmethod
    def get_payment_methods(cls, user_id: int) -> List[Dict[str, Any]]:
        """
        Get saved payment methods for a user.
        
        Args:
            user_id: ID of the user to get payment methods for
            
        Returns:
            List of payment methods
        """
        # In a real implementation, this would retrieve saved payment methods
        # For now, we'll return an empty list
        return []
    
    @classmethod
    def generate_invoice(cls, payment_id: int) -> Dict[str, Any]:
        """
        Generate an invoice for a payment.
        
        Args:
            payment_id: ID of the payment to generate invoice for
            
        Returns:
            Dictionary containing invoice data
        """
        try:
            # Check if payment exists
            try:
                payment = Payment.objects.get(id=payment_id)
            except Payment.DoesNotExist:
                return {'error': _("Payment not found.")}
            
            # Check if payment is completed
            if payment.status != Payment.STATUS_COMPLETED:
                return {'error': _("Can only generate invoices for completed payments.")}
            
            # Generate invoice data
            invoice_data = {
                'invoice_number': f"INV-{payment.id:06d}",
                'date': payment.created_at.strftime('%Y-%m-%d'),
                'status': 'PAID',
                'customer': {
                    'name': payment.user.get_full_name(),
                    'email': payment.user.email,
                    'phone': payment.user.phone or 'N/A'
                },
                'items': [],
                'payment': {
                    'amount': str(payment.amount),
                    'currency': payment.currency,
                    'method': payment.get_payment_method_display(),
                    'transaction_id': payment.transaction_id or 'N/A',
                    'status': payment.get_status_display()
                },
                'total': str(payment.amount),
                'notes': ''
            }
            
            # Add subscription details if applicable
            if payment.subscription:
                subscription = payment.subscription
                plan = subscription.plan
                
                invoice_data['items'].append({
                    'description': f"Subscription to {plan.name}",
                    'quantity': 1,
                    'unit_price': str(plan.price),
                    'total': str(plan.price)
                })
                
                invoice_data['notes'] = f"Subscription period: {subscription.start_date.strftime('%Y-%m-%d')} to {subscription.end_date.strftime('%Y-%m-%d')}"
            
            return invoice_data
            
        except Exception as e:
            logger.error(f"Error generating invoice: {str(e)}", exc_info=True)
            return {'error': _("An error occurred while generating the invoice.")}
    
    @classmethod
    def validate_payment_amount(cls, plan_id: int, amount: float) -> bool:
        """
        Validate a payment amount against a plan price.
        
        Args:
            plan_id: ID of the plan to validate against
            amount: Payment amount to validate
            
        Returns:
            True if amount is valid, False otherwise
        """
        try:
            plan = Plan.objects.get(id=plan_id)
            return float(plan.price) == amount
        except Plan.DoesNotExist:
            return False
        except Exception as e:
            logger.error(f"Error validating payment amount: {str(e)}", exc_info=True)
            return False
    
    @classmethod
    def get_payment_by_transaction_id(cls, transaction_id: str) -> Optional[Payment]:
        """
        Get a payment by its transaction ID.
        
        Args:
            transaction_id: Transaction ID to look up
            
        Returns:
            Payment object if found, None otherwise
        """
        try:
            return Payment.objects.filter(transaction_id=transaction_id).first()
        except Exception as e:
            logger.error(f"Error getting payment by transaction ID: {str(e)}", exc_info=True)
            return None
