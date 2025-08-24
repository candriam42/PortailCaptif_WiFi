"""
Log Model for Captive Portal.

This module defines the Log model for system and user logs.

TODO:
- Implement Log model with required fields
- Add log immutability
- Implement log level handling
- Add log categorization
"""

"""
Log Model for Captive Portal.

This module defines the Log model for system and user logs.
"""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Log(models.Model):
    """
    Log model for system and user logs.
    
    Records system events, user actions, and errors.
    """
    
    # Log level choices
    LEVEL_DEBUG = 'debug'
    LEVEL_INFO = 'info'
    LEVEL_WARNING = 'warning'
    LEVEL_ERROR = 'error'
    LEVEL_CRITICAL = 'critical'
    
    LEVEL_CHOICES = [
        (LEVEL_DEBUG, _('Debug')),
        (LEVEL_INFO, _('Info')),
        (LEVEL_WARNING, _('Warning')),
        (LEVEL_ERROR, _('Error')),
        (LEVEL_CRITICAL, _('Critical')),
    ]
    
    # Module choices
    MODULE_ACCOUNTS = 'accounts'
    MODULE_BILLING = 'billing'
    MODULE_ACCESS = 'access'
    MODULE_AUDIT = 'audit'
    MODULE_NOTIFICATIONS = 'notifications'
    MODULE_SYSTEM = 'system'
    
    MODULE_CHOICES = [
        (MODULE_ACCOUNTS, _('Accounts')),
        (MODULE_BILLING, _('Billing')),
        (MODULE_ACCESS, _('Access')),
        (MODULE_AUDIT, _('Audit')),
        (MODULE_NOTIFICATIONS, _('Notifications')),
        (MODULE_SYSTEM, _('System')),
    ]
    
    actor = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        related_name='logs',
        null=True,
        blank=True,
        verbose_name=_('actor'),
        help_text=_('The user who performed the action (null for system actions)')
    )
    level = models.CharField(
        _('level'),
        max_length=10,
        choices=LEVEL_CHOICES,
        default=LEVEL_INFO,
        help_text=_('The severity level of the log')
    )
    module = models.CharField(
        _('module'),
        max_length=20,
        choices=MODULE_CHOICES,
        default=MODULE_SYSTEM,
        help_text=_('The module that generated the log')
    )
    action = models.CharField(
        _('action'),
        max_length=255,
        help_text=_('The action that was performed')
    )
    details = models.JSONField(
        _('details'),
        blank=True,
        null=True,
        help_text=_('Additional details about the action')
    )
    ip_address = models.GenericIPAddressField(
        _('IP address'),
        blank=True,
        null=True,
        help_text=_('The IP address from which the action was performed')
    )
    user_agent = models.TextField(
        _('user agent'),
        blank=True,
        null=True,
        help_text=_('The user agent of the client that performed the action')
    )
    created_at = models.DateTimeField(
        _('created at'),
        default=timezone.now,
        help_text=_('The date and time when the log was created')
    )
    
    class Meta:
        """Meta options for the Log model."""
        db_table = 'logs'
        verbose_name = _('log')
        verbose_name_plural = _('logs')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['actor'], name='log_actor_idx'),
            models.Index(fields=['level'], name='log_level_idx'),
            models.Index(fields=['module'], name='log_module_idx'),
            models.Index(fields=['action'], name='log_action_idx'),
            models.Index(fields=['created_at'], name='log_created_idx'),
            models.Index(fields=['ip_address'], name='log_ip_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the log."""
        actor_str = self.actor.email if self.actor else 'System'
        return f"Log #{self.id}: [{self.get_level_display()}] {self.action} by {actor_str}"
    
    def save(self, *args, **kwargs):
        """
        Save the log entry.
        
        Overrides the save method to enforce immutability.
        """
        # If the log entry already exists, prevent modification
        if self.pk:
            raise ValueError(_("Log entries are immutable and cannot be modified"))
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        """
        Delete the log entry.
        
        Overrides the delete method to prevent deletion.
        """
        raise ValueError(_("Log entries cannot be deleted"))
    
    @classmethod
    def debug(cls, action, actor=None, details=None, ip_address=None, user_agent=None, module=MODULE_SYSTEM):
        """
        Create a debug log entry.
        
        Args:
            action: Action that was performed
            actor: User who performed the action
            details: Additional details about the action
            ip_address: IP address from which the action was performed
            user_agent: User agent of the client
            module: Module that generated the log
            
        Returns:
            Log: Created log object
        """
        return cls.objects.create(
            actor=actor,
            level=cls.LEVEL_DEBUG,
            module=module,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def info(cls, action, actor=None, details=None, ip_address=None, user_agent=None, module=MODULE_SYSTEM):
        """
        Create an info log entry.
        
        Args:
            action: Action that was performed
            actor: User who performed the action
            details: Additional details about the action
            ip_address: IP address from which the action was performed
            user_agent: User agent of the client
            module: Module that generated the log
            
        Returns:
            Log: Created log object
        """
        return cls.objects.create(
            actor=actor,
            level=cls.LEVEL_INFO,
            module=module,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
        @classmethod
    def warning(cls, action, actor=None, details=None, ip_address=None, user_agent=None, module=MODULE_SYSTEM):
        """
        Create a warning log entry.
        
        Args:
            action: Action that was performed
            actor: User who performed the action
            details: Additional details about the action
            ip_address: IP address from which the action was performed
            user_agent: User agent of the client
            module: Module that generated the log
            
        Returns:
            Log: Created log object
        """
        return cls.objects.create(
            actor=actor,
            level=cls.LEVEL_WARNING,
            module=module,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def error(cls, action, actor=None, details=None, ip_address=None, user_agent=None, module=MODULE_SYSTEM):
        """
        Create an error log entry.
        
        Args:
            action: Action that was performed
            actor: User who performed the action
            details: Additional details about the action
            ip_address: IP address from which the action was performed
            user_agent: User agent of the client
            module: Module that generated the log
            
        Returns:
            Log: Created log object
        """
        return cls.objects.create(
            actor=actor,
            level=cls.LEVEL_ERROR,
            module=module,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def critical(cls, action, actor=None, details=None, ip_address=None, user_agent=None, module=MODULE_SYSTEM):
        """
        Create a critical log entry.
        
        Args:
            action: Action that was performed
            actor: User who performed the action
            details: Additional details about the action
            ip_address: IP address from which the action was performed
            user_agent: User agent of the client
            module: Module that generated the log
            
        Returns:
            Log: Created log object
        """
        return cls.objects.create(
            actor=actor,
            level=cls.LEVEL_CRITICAL,
            module=module,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
