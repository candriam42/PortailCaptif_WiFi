"""
Role Admin for Captive Portal.

This module defines the admin interface for the Role model.

TODO:
- Implement RoleAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from accounts.models import Role


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """
    Admin configuration for Role model.
    
    Customizes the admin interface for the Role model.
    """
    
    # TODO: Implement RoleAdmin configuration
    list_display = ['name', 'description']
    search_fields = ['name', 'description']
    ordering = ['name']