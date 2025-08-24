"""
Voucher Model for Captive Portal.

This module defines the Voucher model for guest access vouchers.

TODO:
- Implement Voucher model with required fields
- Add voucher status tracking
- Implement voucher code generation
- Add voucher validation
"""

"""
Voucher Model for Captive Portal.

This module defines the Voucher model for guest access vouchers.
"""

import random
import string
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def generate_voucher_code():
    """
    Generate a random voucher code.
    
    Returns:
        str: Random 8-character voucher code
    """
    # Generate a random 8-character code with uppercase letters and digits
    chars = string.ascii_uppercase + string.digits
    # Avoid confusing characters like O and 0, I and 1
    chars = chars.replace('O', '').replace('0', '').replace('I', '').replace('1', '')
    return ''.join(random.choice(chars) for _ in range(8))


class Voucher(models.Model):
    """
    Voucher model for guest access vouchers.
    
    Defines vouchers that can be used for guest access to the network.
    """
    
    code = models.CharField(
        _('code'),
        max_length=8,
        unique=True,
        default=generate_voucher_code,
        help_text=_('The voucher code that users will enter')
    )
    created_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='created_vouchers',
        verbose_name=_('created by'),
        help_text=_('The user who created this voucher')
    )
    max_use = models.PositiveIntegerField(
        _('maximum uses'),
        default=1,
        validators=[MinValueValidator(1)],
        help_text=_('The maximum number of times this voucher can be used')
    )
    used_count = models.PositiveIntegerField(
        _('used count'),
        default=0,
        help_text=_('The number of times this voucher has been used')
    )
    quota_data_mb = models.PositiveIntegerField(
        _('data quota (MB)'),
        validators=[MinValueValidator(1)],
        help_text=_('The data quota in megabytes for this voucher')
    )
    quota_duration_min = models.PositiveIntegerField(
        _('time quota (minutes)'),
        validators=[MinValueValidator(1)],
        help_text=_('The time quota in minutes for this voucher')
    )
    max_devices = models.PositiveIntegerField(
        _('maximum devices'),
        default=1,
        validators=[MinValueValidator(1)],
        help_text=_('The maximum number of devices that can use this voucher simultaneously')
    )
    is_active = models.BooleanField(
        _('active'),
        default=True,
        help_text=_('Whether this voucher is active and can be used')
    )
    expires_at = models.DateTimeField(
        _('expires at'),
        help_text=_('The date and time when this voucher expires')
    )
    notes = models.TextField(
        _('notes'),
        blank=True,
        help_text=_('Additional notes about this voucher')
    )
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True
    )
    
    class Meta:
        """Meta options for the Voucher model."""
        db_table = 'vouchers'
        verbose_name = _('voucher')
        verbose_name_plural = _('vouchers')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['code'], name='voucher_code_idx'),
            models.Index(fields=['created_by'], name='voucher_creator_idx'),
            models.Index(fields=['expires_at'], name='voucher_expires_idx'),
            models.Index(fields=['is_active'], name='voucher_active_idx'),
            models.Index(fields=['created_at'], name='voucher_created_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the voucher."""
        return f"Voucher {self.code} ({self.used_count}/{self.max_use})"
    
    def clean(self):
        """Validate the voucher."""
        super().clean()
        
        # Ensure expiration date is in the future
        if self.expires_at and self.expires_at <= timezone.now():
            raise ValidationError({
                'expires_at': _('Expiration date must be in the future.')
            })
    
    def save(self, *args, **kwargs):
        """Save the voucher with validation."""
        # Set a default expiration date if not provided
        if not self.expires_at:
            # Default expiration: 30 days from now
            self.expires_at = timezone.now() + timezone.timedelta(days=30)
            
        self.clean()
        super().save(*args, **kwargs)
    
    def is_valid(self):
        """
        Check if the voucher is valid for use.
        
        Returns:
            bool: True if voucher is valid, False otherwise
        """
        return (
            self.is_active and
            not self.is_expired() and
            not self.has_reached_max_use()
        )
    
    def is_expired(self):
        """
        Check if the voucher is expired.
        
        Returns:
            bool: True if voucher is expired, False otherwise
        """
        return timezone.now() >= self.expires_at
    
    def has_reached_max_use(self):
        """
        Check if the voucher has reached its maximum use count.
        
        Returns:
            bool: True if max use reached, False otherwise
        """
        return self.used_count >= self.max_use
    
    def use(self, user, device):
        """
        Use the voucher for a user and device.
        
        Args:
            user: User using the voucher
            device: Device to use the voucher for
            
        Returns:
            VoucherUsage: Created voucher usage object or None if invalid
        """
        # Check if voucher is valid
        if not self.is_valid():
            return None
            
        # Create voucher usage record
        from access.models import VoucherUsage
        usage = VoucherUsage.objects.create(
            voucher=self,
            user=user,
            device=device,
            used_at=timezone.now()
        )
        
        # Update used count
        self.used_count += 1
        
        # If reached max use, deactivate
        if self.has_reached_max_use():
            self.is_active = False
            
        self.save(update_fields=['used_count', 'is_active'])
        
        return usage
    
    def deactivate(self):
        """
        Deactivate the voucher.
        
        Returns:
            Voucher: Updated voucher object
        """
        self.is_active = False
        self.save(update_fields=['is_active'])
        return self
    
    def get_remaining_uses(self):
        """
        Get the number of remaining uses for the voucher.
        
        Returns:
            int: Number of remaining uses
        """
        return max(0, self.max_use - self.used_count)
    
    def get_expiry_status(self):
        """
        Get the expiry status of the voucher.
        
        Returns:
            str: 'expired', 'expiring_soon', or 'valid'
        """
        if self.is_expired():
            return 'expired'
            
        # Check if expiring within 24 hours
        if (self.expires_at - timezone.now()).total_seconds() < 86400:
            return 'expiring_soon'
            
        return 'valid'
