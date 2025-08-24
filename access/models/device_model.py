"""
Device Model for Captive Portal.

This module defines the Device model for tracking user devices.

TODO:
- Implement Device model with required fields
- Add device status tracking
- Implement MAC address validation
- Add device connection tracking
"""

"""
Device Model for Captive Portal.

This module defines the Device model for tracking user devices.
"""

import re
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def validate_mac_address(value):
    """
    Validate MAC address format.
    
    Args:
        value: MAC address to validate
        
    Raises:
        ValidationError: If the MAC address format is invalid
    """
    # Various MAC address formats: 00:11:22:33:44:55 or 00-11-22-33-44-55 or 001122334455
    pattern = r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$|^([0-9A-Fa-f]{12})$'
    if not re.match(pattern, value):
        raise ValidationError(_('Invalid MAC address format. Use format like 00:11:22:33:44:55 or 00-11-22-33-44-55.'))


class Device(models.Model):
    """
    Device model for tracking user devices.
    
    Tracks devices that connect to the captive portal.
    """
    
    # Status choices for device
    STATUS_ONLINE = 'online'
    STATUS_OFFLINE = 'offline'
    STATUS_BLOCKED = 'blocked'
    
    STATUS_CHOICES = [
        (STATUS_ONLINE, _('Online')),
        (STATUS_OFFLINE, _('Offline')),
        (STATUS_BLOCKED, _('Blocked')),
    ]
    
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='devices',
        verbose_name=_('user'),
        help_text=_('The user who owns this device')
    )
    mac_address = models.CharField(
        _('MAC address'),
        max_length=17,
        unique=True,
        validators=[validate_mac_address],
        help_text=_('The MAC address of the device')
    )
    ip_address = models.GenericIPAddressField(
        _('IP address'),
        blank=True,
        null=True,
        help_text=_('The current IP address of the device')
    )
    hostname = models.CharField(
        _('hostname'),
        max_length=255,
        blank=True,
        null=True,
        help_text=_('The hostname of the device')
    )
    device_type = models.CharField(
        _('device type'),
        max_length=50,
        blank=True,
        null=True,
        help_text=_('The type of device (e.g., smartphone, laptop)')
    )
    user_agent = models.TextField(
        _('user agent'),
        blank=True,
        null=True,
        help_text=_('The user agent string of the device')
    )
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_OFFLINE,
        help_text=_('The current status of the device')
    )
    connected_at = models.DateTimeField(
        _('connected at'),
        blank=True,
        null=True,
        help_text=_('The time when the device last connected')
    )
    disconnected_at = models.DateTimeField(
        _('disconnected at'),
        blank=True,
        null=True,
        help_text=_('The time when the device last disconnected')
    )
    last_activity = models.DateTimeField(
        _('last activity'),
        blank=True,
        null=True,
        help_text=_('The time of the last activity from this device')
    )
    data_used_bytes = models.BigIntegerField(
        _('data used (bytes)'),
        default=0,
        help_text=_('The amount of data used by this device in bytes')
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
        """Meta options for the Device model."""
        db_table = 'devices'
        verbose_name = _('device')
        verbose_name_plural = _('devices')
        ordering = ['-connected_at']
        indexes = [
            models.Index(fields=['mac_address'], name='device_mac_idx'),
            models.Index(fields=['user'], name='device_user_idx'),
            models.Index(fields=['status'], name='device_status_idx'),
            models.Index(fields=['connected_at'], name='device_connected_idx'),
            models.Index(fields=['created_at'], name='device_created_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the device."""
        return f"{self.mac_address} ({self.get_status_display()})"
    
    def clean(self):
        """Validate the device."""
        super().clean()
        
        # Normalize MAC address to lowercase and consistent format (00:11:22:33:44:55)
        if self.mac_address:
            # Remove all non-hexadecimal characters
            mac = re.sub(r'[^0-9a-fA-F]', '', self.mac_address)
            
            # Check length
            if len(mac) != 12:
                raise ValidationError({
                    'mac_address': _('MAC address must contain exactly 12 hexadecimal characters.')
                })
                
            # Format as 00:11:22:33:44:55
            self.mac_address = ':'.join([mac[i:i+2].lower() for i in range(0, 12, 2)])
    
    def save(self, *args, **kwargs):
        """Save the device with validation."""
        self.clean()
        super().save(*args, **kwargs)
    
    def connect(self, ip_address):
        """
        Mark the device as connected.
        
        Args:
            ip_address: IP address of the connection
            
        Returns:
            Device: Updated device object
        """
        now = timezone.now()
        self.ip_address = ip_address
        self.status = self.STATUS_ONLINE
        self.connected_at = now
        self.last_activity = now
        self.disconnected_at = None
        self.save(update_fields=[
            'ip_address', 'status', 'connected_at', 'last_activity', 
            'disconnected_at', 'updated_at'
        ])
        return self
    
    def disconnect(self):
        """
        Mark the device as disconnected.
        
        Returns:
            Device: Updated device object
        """
        now = timezone.now()
        self.status = self.STATUS_OFFLINE
        self.disconnected_at = now
        self.last_activity = now
        self.save(update_fields=['status', 'disconnected_at', 'last_activity', 'updated_at'])
        return self
    
    def block(self):
        """
        Block the device.
        
        Returns:
            Device: Updated device object
        """
        now = timezone.now()
        self.status = self.STATUS_BLOCKED
        self.disconnected_at = now
        self.last_activity = now
        self.save(update_fields=['status', 'disconnected_at', 'last_activity', 'updated_at'])
        return self
    
    def unblock(self):
        """
        Unblock the device.
        
        Returns:
            Device: Updated device object
        """
        self.status = self.STATUS_OFFLINE
        self.save(update_fields=['status', 'updated_at'])
        return self
    
    def is_online(self):
        """
        Check if the device is online.
        
        Returns:
            bool: True if device is online, False otherwise
        """
        return self.status == self.STATUS_ONLINE
    
    def is_blocked(self):
        """
        Check if the device is blocked.
        
        Returns:
            bool: True if device is blocked, False otherwise
        """
        return self.status == self.STATUS_BLOCKED
    
    def update_data_usage(self, bytes_used):
        """
        Update the data usage of the device.
        
        Args:
            bytes_used: Number of bytes used
            
        Returns:
            Device: Updated device object
        """
        self.data_used_bytes += bytes_used
        self.last_activity = timezone.now()
        self.save(update_fields=['data_used_bytes', 'last_activity', 'updated_at'])
        return self
    
    def get_data_usage_mb(self):
        """
        Get the data usage in megabytes.
        
        Returns:
            float: Data usage in MB
        """
        return self.data_used_bytes / (1024 * 1024)
    
    def get_connection_duration(self):
        """
        Get the current or last connection duration.
        
        Returns:
            timedelta: Connection duration or None if never connected
        """
        if not self.connected_at:
            return None
            
        if self.is_online():
            # Currently connected
            return timezone.now() - self.connected_at
        elif self.disconnected_at:
            # Last connection duration
            return self.disconnected_at - self.connected_at
            
        return None
