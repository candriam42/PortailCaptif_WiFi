"""
User Admin for Captive Portal.

This module defines the admin interface for the User model.

TODO:
- Implement UserAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin configuration for User model.
    
    Customizes the admin interface for the User model.
    """
    
    # TODO: Implement UserAdmin configuration
    list_display = ['email', 'first_name', 'last_name', 'is_active', 'is_validated']
    list_filter = ['is_active', 'is_validated', 'role']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'phone')}),
        ('Permissions', {'fields': ('is_active', 'is_validated', 'role')}),
        ('Important dates', {'fields': ('created_at', 'updated_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'password1', 'password2'),
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']