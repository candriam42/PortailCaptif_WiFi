"""
Notification Template Model for Captive Portal.

This module defines the NotificationTemplate model for notification templates.

TODO:
- Implement NotificationTemplate model with required fields
- Add template variable handling
- Implement template validation
- Add template versioning
"""

"""
Notification Template Model for Captive Portal.

This module defines the NotificationTemplate model for notification templates.
"""

import re
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class NotificationTemplate(models.Model):
    """
    NotificationTemplate model for notification templates.
    
    Defines templates for different types of notifications.
    """
    
    # Template type choices (match Notification types)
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
    
    # Template category choices (match Notification categories)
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
    
    name = models.CharField(
        _('name'),
        max_length=100,
        unique=True,
        help_text=_('The unique name of the template')
    )
    type = models.CharField(
        _('type'),
        max_length=10,
        choices=TYPE_CHOICES,
        help_text=_('The type of notification this template is for')
    )
    category = models.CharField(
        _('category'),
        max_length=20,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_SYSTEM,
        help_text=_('The category of notification this template is for')
    )
    subject = models.CharField(
        _('subject'),
        max_length=255,
        blank=True,
        null=True,
        help_text=_('The subject template for email notifications')
    )
    content = models.TextField(
        _('content'),
        help_text=_('The content template with variable placeholders')
    )
    variables = models.JSONField(
        _('variables'),
        default=list,
        help_text=_('List of variables that can be used in this template')
    )
    html_content = models.TextField(
        _('HTML content'),
        blank=True,
        null=True,
        help_text=_('HTML version of the content for email templates')
    )
    description = models.TextField(
        _('description'),
        blank=True,
        help_text=_('Description of the template and its purpose')
    )
    is_active = models.BooleanField(
        _('active'),
        default=True,
        help_text=_('Whether this template is active and can be used')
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
        """Meta options for the NotificationTemplate model."""
        db_table = 'notification_templates'
        verbose_name = _('notification template')
        verbose_name_plural = _('notification templates')
        ordering = ['name']
        indexes = [
            models.Index(fields=['name'], name='ntempl_name_idx'),
            models.Index(fields=['type'], name='ntempl_type_idx'),
            models.Index(fields=['category'], name='ntempl_category_idx'),
            models.Index(fields=['is_active'], name='ntempl_active_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the notification template."""
        return f"{self.name} ({self.get_type_display()})"
    
    def clean(self):
        """Validate the template."""
        super().clean()
        
        # Validate that all template variables are used correctly
        if self.variables:
            self._validate_template_variables()
    
    def _validate_template_variables(self):
        """Validate that template variables are used correctly in content and subject."""
        # Extract all variables used in the template content
        used_variables = set()
        
        # Look for {{ variable }} pattern in content
        pattern = r'\{\{\s*(\w+)\s*\}\}'
        
        if self.content:
            for match in re.finditer(pattern, self.content):
                used_variables.add(match.group(1))
                
        if self.subject:
            for match in re.finditer(pattern, self.subject):
                used_variables.add(match.group(1))
                
        if self.html_content:
            for match in re.finditer(pattern, self.html_content):
                used_variables.add(match.group(1))
        
        # Check that all used variables are declared
        declared_variables = set(self.variables)
        undeclared_variables = used_variables - declared_variables
        
        if undeclared_variables:
            var_list = ', '.join(undeclared_variables)
            raise ValidationError(
                _('Template uses undeclared variables: %(vars)s'),
                params={'vars': var_list}
            )
    
    def render(self, context):
        """
        Render the template with a context.
        
        Args:
            context: Dictionary of variables for template rendering
            
        Returns:
            dict: Dictionary containing rendered subject and content
        """
        result = {
            'type': self.type,
            'content': self._render_text(self.content, context),
        }
        
        if self.subject:
            result['subject'] = self._render_text(self.subject, context)
            
        if self.html_content and self.type == self.TYPE_EMAIL:
            result['html_content'] = self._render_text(self.html_content, context)
            
        return result
    
    def _render_text(self, text, context):
        """
        Render text by replacing variables with their values.
        
        Args:
            text: Text template with variables
            context: Dictionary of variables and their values
            
        Returns:
            str: Rendered text
        """
        if not text:
            return ""
            
        result = text
        for key, value in context.items():
            result = result.replace(f"{{{{ {key} }}}}", str(value))
            
        return result
    
    def validate_variables(self, context):
        """
        Validate that all required variables are present in the context.
        
        Args:
            context: Dictionary of variables for template rendering
            
        Returns:
            (bool, list): Tuple of (is_valid, missing_variables)
        """
        if not self.variables:
            return True, []
            
        missing_variables = []
        for var in self.variables:
            if var not in context:
                missing_variables.append(var)
                
        return len(missing_variables) == 0, missing_variables
    
    @classmethod
    def get_template_by_name(cls, name):
        """
        Get an active template by name.
        
        Args:
            name: Name of the template to retrieve
            
        Returns:
            NotificationTemplate: The template object or None if not found
        """
        try:
            return cls.objects.get(name=name, is_active=True)
        except cls.DoesNotExist:
            return None
    
    @classmethod
    def get_default_template(cls, type, category=None):
        """
        Get a default template for a type and optional category.
        
        Args:
            type: Type of notification template
            category: Optional category of notification template
            
        Returns:
            NotificationTemplate: The template object or None if not found
        """
        query = cls.objects.filter(type=type, is_active=True)
        
        if category:
            query = query.filter(category=category)
            
        return query.first()
