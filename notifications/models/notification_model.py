"""
Notification Model for Captive Portal.

This module defines the Notification model for user notifications.

TODO:
- Implement Notification model with required fields
- Add notification status tracking
- Implement notification type handling
- Add notification scheduling
"""

"""
Notification Model for Captive Portal.

This module defines the Notification model for user notifications.
"""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Notification(models.Model):
    """
    Notification model for user notifications.
    
    Tracks notifications sent to users.
    """
    
    # Notification type choices
    TYPE_EMAIL = 'email'
    TYPE_SMS = 'sms'
    TYPE_IN_APP = 'in_app'
    TYPE_SYSTEM = 'system'
    
    TYPE_CHOICES = [
        (TYPE_EMAIL, _('Email')),
        (TYPE_SMS, _('SMS')),
        (TYPE_IN_APP, _('In-App')),
        (TYPE_SYSTEM, _('System')),
    ]
    
    # Notification status choices
    STATUS_PENDING = 'pending'
    STATUS_SENT = 'sent'
    STATUS_DELIVERED = 'delivered'
    STATUS_FAILED = 'failed'
    STATUS_READ = 'read'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, _('Pending')),
        (STATUS_SENT, _('Sent')),
        (STATUS_DELIVERED, _('Delivered')),
        (STATUS_FAILED, _('Failed')),
        (STATUS_READ, _('Read')),
    ]
    
    # Notification category choices
    CATEGORY_ACCOUNT = 'account'
    CATEGORY_BILLING = 'billing'
    CATEGORY_QUOTA = 'quota'
    CATEGORY_SECURITY = 'security'
    CATEGORY_SYSTEM = 'system'
    
    CATEGORY_CHOICES = [
        (CATEGORY_ACCOUNT, _('Account')),
        (CATEGORY_BILLING, _('Billing')),
        (CATEGORY_QUOTA, _('Quota')),
        (CATEGORY_SECURITY, _('Security')),
        (CATEGORY_SYSTEM, _('System')),
    ]
    
    # Notification priority choices
    PRIORITY_LOW = 'low'
    PRIORITY_NORMAL = 'normal'
    PRIORITY_HIGH = 'high'
    
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, _('Low')),
        (PRIORITY_NORMAL, _('Normal')),
        (PRIORITY_HIGH, _('High')),
    ]
    
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=_('user'),
        help_text=_('The user who receives this notification')
    )
    type = models.CharField(
        _('type'),
        max_length=10,
        choices=TYPE_CHOICES,
        help_text=_('The type of notification')
    )
    category = models.CharField(
        _('category'),
        max_length=20,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_SYSTEM,
        help_text=_('The category of notification')
    )
    priority = models.CharField(
        _('priority'),
        max_length=10,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_NORMAL,
        help_text=_('The priority of the notification')
    )
    subject = models.CharField(
        _('subject'),
        max_length=255,
        blank=True,
        null=True,
        help_text=_('The subject or title of the notification')
    )
    message = models.TextField(
        _('message'),
        help_text=_('The content of the notification')
    )
    status = models.CharField(
        _('status'),
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        help_text=_('The current status of the notification')
    )
    template = models.ForeignKey(
        'notifications.NotificationTemplate',
        on_delete=models.SET_NULL,
        related_name='notifications',
        null=True,
        blank=True,
        verbose_name=_('template'),
        help_text=_('The template used to generate this notification')
    )
    data = models.JSONField(
        _('data'),
        blank=True,
        null=True,
        help_text=_('Additional data related to the notification')
    )
    external_id = models.CharField(
        _('external ID'),
        max_length=255,
        blank=True,
        null=True,
        help_text=_('External identifier for tracking with third-party services')
    )
    sent_at = models.DateTimeField(
        _('sent at'),
        blank=True,
        null=True,
        help_text=_('The date and time when the notification was sent')
    )
    delivered_at = models.DateTimeField(
        _('delivered at'),
        blank=True,
        null=True,
        help_text=_('The date and time when the notification was delivered')
    )
    read_at = models.DateTimeField(
        _('read at'),
        blank=True,
        null=True,
        help_text=_('The date and time when the notification was read')
    )
    created_at = models.DateTimeField(
        _('created at'),
        default=timezone.now,
        help_text=_('The date and time when the notification was created')
    )
    
    class Meta:
        """Meta options for the Notification model."""
        db_table = 'notifications'
        verbose_name = _('notification')
        verbose_name_plural = _('notifications')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user'], name='notif_user_idx'),
            models.Index(fields=['type'], name='notif_type_idx'),
            models.Index(fields=['status'], name='notif_status_idx'),
            models.Index(fields=['category'], name='notif_category_idx'),
            models.Index(fields=['priority'], name='notif_priority_idx'),
            models.Index(fields=['created_at'], name='notif_created_idx'),
            models.Index(fields=['sent_at'], name='notif_sent_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the notification."""
        return f"Notification #{self.id}: {self.type} - {self.get_status_display()}"
    
    def mark_as_sent(self, external_id=None):
        """
        Mark the notification as sent.
        
        Args:
            external_id: Optional external identifier from the delivery service
            
        Returns:
            Notification: Updated notification object
        """
        now = timezone.now()
        self.status = self.STATUS_SENT
        self.sent_at = now
        
        if external_id:
            self.external_id = external_id
            
        self.save(update_fields=['status', 'sent_at', 'external_id'])
        return self
    
    def mark_as_delivered(self):
        """
        Mark the notification as delivered.
        
        Returns:
            Notification: Updated notification object
        """
        now = timezone.now()
        self.status = self.STATUS_DELIVERED
        self.delivered_at = now
        self.save(update_fields=['status', 'delivered_at'])
        return self
    
    def mark_as_read(self):
        """
        Mark the notification as read.
        
        Returns:
            Notification: Updated notification object
        """
        now = timezone.now()
        self.status = self.STATUS_READ
        self.read_at = now
        self.save(update_fields=['status', 'read_at'])
        return self
    
    def mark_as_failed(self, reason=None):
        """
        Mark the notification as failed.
        
        Args:
            reason: Optional reason for failure
            
        Returns:
            Notification: Updated notification object
        """
        self.status = self.STATUS_FAILED
        
        if reason:
            if not self.data:
                self.data = {}
            self.data['failure_reason'] = reason
            
        self.save(update_fields=['status', 'data'])
        return self
    
    @property
    def is_read(self):
        """Check if the notification has been read."""
        return self.status == self.STATUS_READ
    
    @property
    def is_delivered(self):
        """Check if the notification has been delivered."""
        return self.status in [self.STATUS_DELIVERED, self.STATUS_READ]
    
    @property
    def is_sent(self):
        """Check if the notification has been sent."""
        return self.status in [self.STATUS_SENT, self.STATUS_DELIVERED, self.STATUS_READ]
    
    @property
    def is_failed(self):
        """Check if the notification delivery failed."""
        return self.status == self.STATUS_FAILED
    
    @property
    def is_pending(self):
        """Check if the notification is pending."""
        return self.status == self.STATUS_PENDING
    
    @property
    def short_message(self):
        """Get a shortened version of the message for display."""
        if not self.message:
            return ""
        
        if len(self.message) <= 100:
            return self.message
        
        return self.message[:97] + "..."
