"""
Subscription Model for Captive Portal.

This module defines the Subscription model for user subscriptions.

TODO:
- Implement Subscription model with required fields
- Add subscription status tracking
- Implement subscription validation
- Add subscription lifecycle hooks
"""

"""
Subscription Model for Captive Portal.

This module defines the Subscription model for user subscriptions.
"""

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Subscription(models.Model):
    """
    Subscription model for user subscriptions.
    
    Tracks user subscriptions to service plans.
    """
    
    # Status choices for subscription
    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_EXPIRED = 'expired'
    STATUS_CANCELLED = 'cancelled'
    STATUS_PENDING = 'pending'
    
    STATUS_CHOICES = [
        (STATUS_ACTIVE, _('Active')),
        (STATUS_INACTIVE, _('Inactive')),
        (STATUS_EXPIRED, _('Expired')),
        (STATUS_CANCELLED, _('Cancelled')),
        (STATUS_PENDING, _('Pending')),
    ]
    
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='subscriptions',
        verbose_name=_('user'),
        help_text=_('The user who owns this subscription')
    )
    plan = models.ForeignKey(
        'billing.Plan',
        on_delete=models.PROTECT,
        related_name='subscriptions',
        verbose_name=_('plan'),
        help_text=_('The plan associated with this subscription')
    )
    start_date = models.DateTimeField(
        _('start date'),
        default=timezone.now,
        help_text=_('The date when this subscription starts')
    )
    end_date = models.DateTimeField(
        _('end date'),
        help_text=_('The date when this subscription ends')
    )
    is_active = models.BooleanField(
        _('active'),
        default=True,
        help_text=_('Whether this subscription is currently active')
    )
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        help_text=_('The current status of this subscription')
    )
    auto_renew = models.BooleanField(
        _('auto renew'),
        default=False,
        help_text=_('Whether this subscription should automatically renew')
    )
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )
    
    class Meta:
        """Meta options for the Subscription model."""
        db_table = 'subscriptions'
        verbose_name = _('subscription')
        verbose_name_plural = _('subscriptions')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user'], name='sub_user_idx'),
            models.Index(fields=['plan'], name='sub_plan_idx'),
            models.Index(fields=['status'], name='sub_status_idx'),
            models.Index(fields=['start_date'], name='sub_start_date_idx'),
            models.Index(fields=['end_date'], name='sub_end_date_idx'),
            models.Index(fields=['created_at'], name='sub_created_at_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the subscription."""
        return f"Subscription #{self.id} - {self.user.email} - {self.plan.name}"
    
    def clean(self):
        """Validate the subscription."""
        super().clean()
        
        # Ensure end_date is after start_date
        if self.end_date and self.start_date and self.end_date <= self.start_date:
            raise ValidationError({
                'end_date': _('End date must be after start date.')
            })
    
    def save(self, *args, **kwargs):
        """Save the subscription with validation."""
        # Set end_date if not set and plan has duration
        if not self.end_date and self.plan and self.plan.duration_days > 0:
            self.end_date = self.start_date + timezone.timedelta(days=self.plan.duration_days)
            
        # Update status based on dates if not explicitly set
        self.update_status()
            
        super().save(*args, **kwargs)
    
    def update_status(self):
        """Update the subscription status based on dates and is_active flag."""
        now = timezone.now()
        
        if not self.is_active:
            self.status = self.STATUS_INACTIVE
        elif self.end_date < now:
            self.status = self.STATUS_EXPIRED
            self.is_active = False
        elif self.start_date > now:
            self.status = self.STATUS_PENDING
        else:
            self.status = self.STATUS_ACTIVE
    
    def is_expired(self):
        """Check if the subscription is expired."""
        return self.end_date < timezone.now()
    
    def days_remaining(self):
        """Calculate the number of days remaining in the subscription."""
        if self.is_expired():
            return 0
        
        now = timezone.now()
        if self.start_date > now:
            # Subscription hasn't started yet
            delta = self.end_date - self.start_date
        else:
            delta = self.end_date - now
            
        return max(0, delta.days)
    
    def cancel(self):
        """Cancel the subscription."""
        self.is_active = False
        self.status = self.STATUS_CANCELLED
        self.save(update_fields=['is_active', 'status', 'updated_at'])
    
    def renew(self, days=None):
        """
        Renew the subscription for a specified number of days.
        
        Args:
            days: Optional number of days to renew for. If not provided,
                 the plan's duration_days will be used.
        
        Returns:
            bool: True if renewal was successful, False otherwise
        """
        # If subscription is cancelled, we can't renew it
        if self.status == self.STATUS_CANCELLED:
            return False
            
        # Use plan duration if days not specified
        if days is None and self.plan:
            days = self.plan.duration_days
        
        if days is None or days <= 0:
            return False
            
        # Set new dates
        now = timezone.now()
        if self.end_date > now:
            # If not expired, extend from end date
            self.end_date = self.end_date + timezone.timedelta(days=days)
        else:
            # If expired, start from now
            self.start_date = now
            self.end_date = now + timezone.timedelta(days=days)
            
        self.is_active = True
        self.status = self.STATUS_ACTIVE
        self.save(update_fields=['start_date', 'end_date', 'is_active', 'status', 'updated_at'])
        return True
    
    def get_usage_percentage(self):
        """
        Calculate the percentage of subscription period used.
        
        Returns:
            float: Percentage of subscription period used (0-100)
        """
        now = timezone.now()
        
        if now < self.start_date:
            return 0
        
        if now > self.end_date:
            return 100
            
        total_seconds = (self.end_date - self.start_date).total_seconds()
        if total_seconds <= 0:
            return 100
            
        used_seconds = (now - self.start_date).total_seconds()
        percentage = (used_seconds / total_seconds) * 100
        
        return min(100, max(0, percentage))
