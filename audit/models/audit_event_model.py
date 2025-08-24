"""
Audit Event Model for Captive Portal.

This module defines the AuditEvent model for security audit events.

TODO:
- Implement AuditEvent model with required fields
- Add event immutability
- Implement event severity handling
- Add event categorization
"""

"""
Audit Event Model for Captive Portal.

This module defines the AuditEvent model for security audit events.
"""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class AuditEvent(models.Model):
    """
    AuditEvent model for security audit events.
    
    Records security-related events for compliance and auditing.
    """
    
    # Event type choices
    TYPE_AUTHENTICATION = 'authentication'
    TYPE_AUTHORIZATION = 'authorization'
    TYPE_DATA_ACCESS = 'data_access'
    TYPE_DATA_MODIFICATION = 'data_modification'
    TYPE_SYSTEM_CHANGE = 'system_change'
    TYPE_SECURITY_ALERT = 'security_alert'
    TYPE_COMPLIANCE = 'compliance'
    
    EVENT_TYPE_CHOICES = [
        (TYPE_AUTHENTICATION, _('Authentication')),
        (TYPE_AUTHORIZATION, _('Authorization')),
        (TYPE_DATA_ACCESS, _('Data Access')),
        (TYPE_DATA_MODIFICATION, _('Data Modification')),
        (TYPE_SYSTEM_CHANGE, _('System Change')),
        (TYPE_SECURITY_ALERT, _('Security Alert')),
        (TYPE_COMPLIANCE, _('Compliance')),
    ]
    
    # Severity choices
    SEVERITY_LOW = 'low'
    SEVERITY_MEDIUM = 'medium'
    SEVERITY_HIGH = 'high'
    SEVERITY_CRITICAL = 'critical'
    
    SEVERITY_CHOICES = [
        (SEVERITY_LOW, _('Low')),
        (SEVERITY_MEDIUM, _('Medium')),
        (SEVERITY_HIGH, _('High')),
        (SEVERITY_CRITICAL, _('Critical')),
    ]
    
    # Resource type choices
    RESOURCE_USER = 'user'
    RESOURCE_ROLE = 'role'
    RESOURCE_SUBSCRIPTION = 'subscription'
    RESOURCE_PLAN = 'plan'
    RESOURCE_PAYMENT = 'payment'
    RESOURCE_DEVICE = 'device'
    RESOURCE_VOUCHER = 'voucher'
    RESOURCE_SYSTEM = 'system'
    RESOURCE_CONFIGURATION = 'configuration'
    
    RESOURCE_TYPE_CHOICES = [
        (RESOURCE_USER, _('User')),
        (RESOURCE_ROLE, _('Role')),
        (RESOURCE_SUBSCRIPTION, _('Subscription')),
        (RESOURCE_PLAN, _('Plan')),
        (RESOURCE_PAYMENT, _('Payment')),
        (RESOURCE_DEVICE, _('Device')),
        (RESOURCE_VOUCHER, _('Voucher')),
        (RESOURCE_SYSTEM, _('System')),
        (RESOURCE_CONFIGURATION, _('Configuration')),
    ]
    
    event_type = models.CharField(
        _('event type'),
        max_length=50,
        choices=EVENT_TYPE_CHOICES,
        help_text=_('The type of audit event')
    )
    severity = models.CharField(
        _('severity'),
        max_length=10,
        choices=SEVERITY_CHOICES,
        default=SEVERITY_MEDIUM,
        help_text=_('The severity level of the audit event')
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        related_name='audit_events',
        null=True,
        blank=True,
        verbose_name=_('user'),
        help_text=_('The user associated with this audit event')
    )
    resource_type = models.CharField(
        _('resource type'),
        max_length=50,
        choices=RESOURCE_TYPE_CHOICES,
        help_text=_('The type of resource involved in the audit event')
    )
    resource_id = models.CharField(
        _('resource ID'),
        max_length=255,
        blank=True,
        null=True,
        help_text=_('The identifier of the resource involved in the audit event')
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
        help_text=_('Additional details about the audit event')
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
        help_text=_('The date and time when the audit event was recorded')
    )
    
    class Meta:
        """Meta options for the AuditEvent model."""
        db_table = 'audit_events'
        verbose_name = _('audit event')
        verbose_name_plural = _('audit events')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type'], name='audit_event_type_idx'),
            models.Index(fields=['severity'], name='audit_severity_idx'),
            models.Index(fields=['user'], name='audit_user_idx'),
            models.Index(fields=['resource_type'], name='audit_resource_type_idx'),
            models.Index(fields=['action'], name='audit_action_idx'),
            models.Index(fields=['created_at'], name='audit_created_idx'),
            models.Index(fields=['ip_address'], name='audit_ip_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the audit event."""
        return f"Audit Event #{self.id}: {self.event_type} - {self.action}"
    
    def save(self, *args, **kwargs):
        """
        Save the audit event.
        
        Overrides the save method to enforce immutability.
        """
        # If the audit event already exists, prevent modification
        if self.pk:
            raise ValueError(_("Audit events are immutable and cannot be modified"))
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        """
        Delete the audit event.
        
        Overrides the delete method to prevent deletion.
        """
        raise ValueError(_("Audit events cannot be deleted"))
    
    @classmethod
    def record_authentication(cls, user, action, success, ip_address=None, user_agent=None, details=None):
        """
        Record an authentication audit event.
        
        Args:
            user: User who attempted authentication
            action: Specific authentication action (e.g., 'login', 'logout')
            success: Whether authentication was successful
            ip_address: IP address from which authentication was attempted
            user_agent: User agent of the client
            details: Additional details about the authentication
            
        Returns:
            AuditEvent: Created audit event object
        """
        if details is None:
            details = {}
        
        details['success'] = success
        
        severity = cls.SEVERITY_LOW if success else cls.SEVERITY_MEDIUM
        
        return cls.objects.create(
            event_type=cls.TYPE_AUTHENTICATION,
            severity=severity,
            user=user,
            resource_type=cls.RESOURCE_USER,
            resource_id=str(user.id) if user else None,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def record_authorization(cls, user, action, resource_type, resource_id, success, ip_address=None, user_agent=None, details=None):
        """
        Record an authorization audit event.
        
        Args:
            user: User who attempted the action
            action: Specific authorization action (e.g., 'access_admin', 'modify_user')
            resource_type: Type of resource that was accessed
            resource_id: ID of the resource that was accessed
            success: Whether authorization was successful
            ip_address: IP address from which authorization was attempted
            user_agent: User agent of the client
            details: Additional details about the authorization
            
        Returns:
            AuditEvent: Created audit event object
        """
        if details is None:
            details = {}
        
        details['success'] = success
        
        severity = cls.SEVERITY_LOW if success else cls.SEVERITY_HIGH
        
        return cls.objects.create(
            event_type=cls.TYPE_AUTHORIZATION,
            severity=severity,
            user=user,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def record_data_access(cls, user, action, resource_type, resource_id, ip_address=None, user_agent=None, details=None):
        """
        Record a data access audit event.
        
        Args:
            user: User who accessed the data
            action: Specific data access action (e.g., 'view', 'export')
            resource_type: Type of resource that was accessed
            resource_id: ID of the resource that was accessed
            ip_address: IP address from which data was accessed
            user_agent: User agent of the client
            details: Additional details about the data access
            
        Returns:
            AuditEvent: Created audit event object
        """
        return cls.objects.create(
            event_type=cls.TYPE_DATA_ACCESS,
            severity=cls.SEVERITY_LOW,
            user=user,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def record_data_modification(cls, user, action, resource_type, resource_id, ip_address=None, user_agent=None, details=None):
        """
        Record a data modification audit event.
        
        Args:
            user: User who modified the data
            action: Specific data modification action (e.g., 'create', 'update', 'delete')
            resource_type: Type of resource that was modified
            resource_id: ID of the resource that was modified
            ip_address: IP address from which data was modified
            user_agent: User agent of the client
            details: Additional details about the data modification
            
        Returns:
            AuditEvent: Created audit event object
        """
        severity = cls.SEVERITY_MEDIUM
        
        # If this is a delete operation or modifies sensitive data, increase severity
        if action == 'delete' or (details and details.get('sensitive', False)):
            severity = cls.SEVERITY_HIGH
        
        return cls.objects.create(
            event_type=cls.TYPE_DATA_MODIFICATION,
            severity=severity,
            user=user,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def record_system_change(cls, user, action, details=None, ip_address=None, user_agent=None):
        """
        Record a system change audit event.
        
        Args:
            user: User who made the system change
            action: Specific system change action (e.g., 'update_settings', 'restart')
            details: Additional details about the system change
            ip_address: IP address from which the system change was made
            user_agent: User agent of the client
            
        Returns:
            AuditEvent: Created audit event object
        """
        return cls.objects.create(
            event_type=cls.TYPE_SYSTEM_CHANGE,
            severity=cls.SEVERITY_HIGH,
            user=user,
            resource_type=cls.RESOURCE_SYSTEM,
            resource_id='system',
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def record_security_alert(cls, severity, action, details=None, user=None, ip_address=None, user_agent=None):
        """
        Record a security alert audit event.
        
        Args:
            severity: Severity of the security alert
            action: Specific security alert action (e.g., 'brute_force_attempt', 'suspicious_activity')
            details: Additional details about the security alert
            user: User associated with the security alert, if any
            ip_address: IP address associated with the security alert
            user_agent: User agent associated with the security alert
            
        Returns:
            AuditEvent: Created audit event object
        """
        return cls.objects.create(
            event_type=cls.TYPE_SECURITY_ALERT,
            severity=severity,
            user=user,
            resource_type=cls.RESOURCE_SYSTEM,
            resource_id='security',
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
