"""
Payment Model for Captive Portal.

This module defines the Payment model for tracking payments.

TODO:
- Implement Payment model with required fields
- Add payment status tracking
- Implement payment validation
- Add payment receipt generation
"""

"""
Payment Model for Captive Portal.

This module defines the Payment model for tracking payments.
"""

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Payment(models.Model):
    """
    Payment model for tracking payments.
    
    Records payments made by users for subscriptions.
    """
    
    # Payment status choices
    STATUS_PENDING = 'pending'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    STATUS_REFUNDED = 'refunded'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, _('Pending')),
        (STATUS_COMPLETED, _('Completed')),
        (STATUS_FAILED, _('Failed')),
        (STATUS_REFUNDED, _('Refunded')),
    ]
    
    # Payment method choices
    METHOD_CREDIT_CARD = 'credit_card'
    METHOD_PAYPAL = 'paypal'
    METHOD_BANK_TRANSFER = 'bank_transfer'
    METHOD_CASH = 'cash'
    
    PAYMENT_METHOD_CHOICES = [
        (METHOD_CREDIT_CARD, _('Credit Card')),
        (METHOD_PAYPAL, _('PayPal')),
        (METHOD_BANK_TRANSFER, _('Bank Transfer')),
        (METHOD_CASH, _('Cash')),
    ]
    
    # Currency choices
    CURRENCY_USD = 'USD'
    CURRENCY_EUR = 'EUR'
    CURRENCY_GBP = 'GBP'
    
    CURRENCY_CHOICES = [
        (CURRENCY_USD, _('US Dollar')),
        (CURRENCY_EUR, _('Euro')),
        (CURRENCY_GBP, _('British Pound')),
    ]
    
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name=_('user'),
        help_text=_('The user who made the payment')
    )
    subscription = models.ForeignKey(
        'billing.Subscription',
        on_delete=models.SET_NULL,
        related_name='payments',
        null=True,
        blank=True,
        verbose_name=_('subscription'),
        help_text=_('The subscription associated with this payment')
    )
    amount = models.DecimalField(
        _('amount'),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text=_('The payment amount')
    )
    currency = models.CharField(
        _('currency'),
        max_length=3,
        choices=CURRENCY_CHOICES,
        default=CURRENCY_USD,
        help_text=_('The payment currency')
    )
    payment_method = models.CharField(
        _('payment method'),
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        help_text=_('The method used for payment')
    )
    transaction_id = models.CharField(
        _('transaction ID'),
        max_length=255,
        blank=True,
        null=True,
        help_text=_('The external transaction ID from the payment processor')
    )
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        help_text=_('The current status of the payment')
    )
    refund_reason = models.TextField(
        _('refund reason'),
        blank=True,
        null=True,
        help_text=_('The reason for refund if payment was refunded')
    )
    payment_data = models.JSONField(
        _('payment data'),
        blank=True,
        null=True,
        help_text=_('Additional payment data from the payment processor')
    )
    created_at = models.DateTimeField(
        _('created at'),
        default=timezone.now
    )
    
    class Meta:
        """Meta options for the Payment model."""
        db_table = 'payments'
        verbose_name = _('payment')
        verbose_name_plural = _('payments')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user'], name='payment_user_idx'),
            models.Index(fields=['subscription'], name='payment_sub_idx'),
            models.Index(fields=['status'], name='payment_status_idx'),
            models.Index(fields=['transaction_id'], name='payment_trans_idx'),
            models.Index(fields=['created_at'], name='payment_created_at_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the payment."""
        return f"Payment #{self.id} - {self.amount} {self.currency} - {self.get_status_display()}"
    
    def generate_receipt(self):
        """
        Generate a receipt for the payment.
        
        Returns:
            dict: Receipt data dictionary
        """
        if self.status != self.STATUS_COMPLETED:
            return None
            
        receipt = {
            'receipt_id': f"RCPT-{self.id}",
            'transaction_id': self.transaction_id or f"TXN-{self.id}",
            'date': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'customer': {
                'name': self.user.get_full_name(),
                'email': self.user.email,
            },
            'amount': str(self.amount),
            'currency': self.currency,
            'payment_method': self.get_payment_method_display(),
            'status': self.get_status_display(),
        }
        
        if self.subscription:
            receipt['subscription'] = {
                'id': self.subscription.id,
                'plan': self.subscription.plan.name,
                'start_date': self.subscription.start_date.strftime('%Y-%m-%d'),
                'end_date': self.subscription.end_date.strftime('%Y-%m-%d'),
            }
            
        return receipt
    
    def mark_as_completed(self, transaction_id=None, payment_data=None):
        """
        Mark the payment as completed.
        
        Args:
            transaction_id: Optional transaction ID from payment processor
            payment_data: Optional additional payment data
            
        Returns:
            Payment: The updated payment object
        """
        if transaction_id:
            self.transaction_id = transaction_id
            
        if payment_data:
            self.payment_data = payment_data
            
        self.status = self.STATUS_COMPLETED
        self.save(update_fields=['transaction_id', 'payment_data', 'status'])
        return self
    
    def mark_as_failed(self, payment_data=None):
        """
        Mark the payment as failed.
        
        Args:
            payment_data: Optional additional payment data with failure details
            
        Returns:
            Payment: The updated payment object
        """
        if payment_data:
            self.payment_data = payment_data
            
        self.status = self.STATUS_FAILED
        self.save(update_fields=['payment_data', 'status'])
        return self
    
    def process_refund(self, reason=None, payment_data=None):
        """
        Process a refund for the payment.
        
        Args:
            reason: Reason for the refund
            payment_data: Optional additional payment data for the refund
            
        Returns:
            Payment: The updated payment object
        """
        if self.status != self.STATUS_COMPLETED:
            return False
            
        self.refund_reason = reason
        
        if payment_data:
            if not self.payment_data:
                self.payment_data = {}
            self.payment_data['refund_data'] = payment_data
            
        self.status = self.STATUS_REFUNDED
        self.save(update_fields=['refund_reason', 'payment_data', 'status'])
        return self
