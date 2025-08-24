"""
Voucher Usage Model for Captive Portal.

This module defines the VoucherUsage model for tracking voucher usage.

TODO:
- Implement VoucherUsage model with required fields
- Add usage tracking
- Implement usage validation
"""

"""
Voucher Usage Model for Captive Portal.

This module defines the VoucherUsage model for tracking voucher usage.
"""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class VoucherUsage(models.Model):
    """
    VoucherUsage model for tracking voucher usage.
    
    Tracks when and by whom vouchers are used.
    """
    
    voucher = models.ForeignKey(
        'access.Voucher',
        on_delete=models.CASCADE,
        related_name='usages',
        verbose_name=_('voucher'),
        help_text=_('The voucher that was used')
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='voucher_usages',
        verbose_name=_('user'),
        help_text=_('The user who used the voucher')
    )
    device = models.ForeignKey(
        'access.Device',
        on_delete=models.CASCADE,
        related_name='voucher_usages',
        verbose_name=_('device'),
        help_text=_('The device that used the voucher')
    )
    used_at = models.DateTimeField(
        _('used at'),
        default=timezone.now,
        help_text=_('The date and time when the voucher was used')
    )
    data_used_bytes = models.BigIntegerField(
        _('data used (bytes)'),
        default=0,
        help_text=_('The amount of data used from this voucher in bytes')
    )
    time_used_seconds = models.PositiveIntegerField(
        _('time used (seconds)'),
        default=0,
        help_text=_('The amount of time used from this voucher in seconds')
    )
    is_active = models.BooleanField(
        _('active'),
        default=True,
        help_text=_('Whether this voucher usage is currently active')
    )
    ip_address = models.GenericIPAddressField(
        _('IP address'),
        blank=True,
        null=True,
        help_text=_('The IP address of the device when the voucher was used')
    )
    
    class Meta:
        """Meta options for the VoucherUsage model."""
        db_table = 'voucher_usage'
        verbose_name = _('voucher usage')
        verbose_name_plural = _('voucher usages')
        ordering = ['-used_at']
        indexes = [
            models.Index(fields=['voucher'], name='vusage_voucher_idx'),
            models.Index(fields=['user'], name='vusage_user_idx'),
            models.Index(fields=['device'], name='vusage_device_idx'),
            models.Index(fields=['used_at'], name='vusage_used_at_idx'),
            models.Index(fields=['is_active'], name='vusage_active_idx'),
        ]
        # Ensure a device can only use a voucher once
        constraints = [
            models.UniqueConstraint(
                fields=['voucher', 'device'],
                name='unique_voucher_device'
            )
        ]
    
    def __str__(self):
        """Return string representation of the voucher usage."""
        return f"Voucher {self.voucher.code} used by {self.user.email} on {self.used_at.strftime('%Y-%m-%d %H:%M')}"
    
    def update_data_usage(self, bytes_used):
        """
        Update the data usage for this voucher usage.
        
        Args:
            bytes_used: Number of bytes used
            
        Returns:
            VoucherUsage: Updated voucher usage object
        """
        self.data_used_bytes += bytes_used
        self.save(update_fields=['data_used_bytes'])
        return self
    
    def update_time_usage(self, seconds_used):
        """
        Update the time usage for this voucher usage.
        
        Args:
            seconds_used: Number of seconds used
            
        Returns:
            VoucherUsage: Updated voucher usage object
        """
        self.time_used_seconds += seconds_used
        self.save(update_fields=['time_used_seconds'])
        return self
    
    def deactivate(self):
        """
        Deactivate this voucher usage.
        
        Returns:
            VoucherUsage: Updated voucher usage object
        """
        self.is_active = False
        self.save(update_fields=['is_active'])
        return self
    
    def get_data_usage_mb(self):
        """
        Get the data usage in megabytes.
        
        Returns:
            float: Data usage in MB
        """
        return self.data_used_bytes / (1024 * 1024)
    
    def get_time_usage_minutes(self):
        """
        Get the time usage in minutes.
        
        Returns:
            float: Time usage in minutes
        """
        return self.time_used_seconds / 60
    
    def get_data_usage_percentage(self):
        """
        Calculate the percentage of data quota used.
        
        Returns:
            float: Percentage of data quota used (0-100)
        """
        quota_bytes = self.voucher.quota_data_mb * 1024 * 1024
        if quota_bytes <= 0:
            return 100
        
        percentage = (self.data_used_bytes / quota_bytes) * 100
        return min(100, max(0, percentage))
    
    def get_time_usage_percentage(self):
        """
        Calculate the percentage of time quota used.
        
        Returns:
            float: Percentage of time quota used (0-100)
        """
        quota_seconds = self.voucher.quota_duration_min * 60
        if quota_seconds <= 0:
            return 100
        
        percentage = (self.time_used_seconds / quota_seconds) * 100
        return min(100, max(0, percentage))
