"""
Role Model for Captive Portal.

This module defines the Role model for user roles in the system.

TODO:
- Implement Role model with required fields
- Add role-based permissions
- Implement role hierarchy
- Add predefined roles (superadmin, admin, subscriber, guest)
"""

"""
Role Model for Captive Portal.

This module defines the Role model for user roles in the system.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _


class Role(models.Model):
    """
    Role model for user roles.
    
    Defines the available roles in the system and their permissions.
    """
    
    SUPERADMIN = 'superadmin'
    ADMIN = 'admin'
    SUBSCRIBER = 'subscriber'
    GUEST = 'guest'
    
    ROLE_CHOICES = [
        (SUPERADMIN, _('Super Administrator')),
        (ADMIN, _('Administrator')),
        (SUBSCRIBER, _('Subscriber')),
        (GUEST, _('Guest')),
    ]
    
    name = models.CharField(
        _('name'),
        max_length=50,
        choices=ROLE_CHOICES,
        unique=True,
        help_text=_('The name of the role')
    )
    description = models.TextField(
        _('description'),
        blank=True,
        help_text=_('A description of the role and its permissions')
    )
    
    class Meta:
        """Meta options for the Role model."""
        db_table = 'roles'
        verbose_name = _('role')
        verbose_name_plural = _('roles')
        ordering = ['name']
        
    def __str__(self):
        """Return string representation of the role."""
        return self.get_name_display()
    
    @classmethod
    def create_default_roles(cls):
        """Create the default roles if they don't exist."""
        for role_name, _ in cls.ROLE_CHOICES:
            cls.objects.get_or_create(
                name=role_name,
                defaults={
                    'description': f"Default {role_name} role"
                }
            )
    
    def is_admin_role(self):
        """Check if this is an admin-level role."""
        return self.name in [self.SUPERADMIN, self.ADMIN]
    
    def is_subscriber_role(self):
        """Check if this is a subscriber role."""
        return self.name == self.SUBSCRIBER
    
    def is_guest_role(self):
        """Check if this is a guest role."""
        return self.name == self.GUEST
