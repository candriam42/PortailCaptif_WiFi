"""
Log Admin for Captive Portal.

This module defines the admin interface for the Log model.

TODO:
- Implement LogAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from audit.models import Log


@admin.register(Log)
class LogAdmin(admin.ModelAdmin):
    """
    Admin configuration for Log model.
    
    Customizes the admin interface for the Log model.
    """
    
    # TODO: Implement LogAdmin configuration
    list_display = ['id', 'actor', 'action', 'ip_address', 'created_at']
    list_filter = ['action', 'created_at']
    search_fields = ['actor__email', 'action', 'details', 'ip_address']
    readonly_fields = ['actor', 'action', 'details', 'ip_address', 'created_at']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
    
    def has_add_permission(self, request):
        """Disable adding logs through admin."""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Disable changing logs through admin."""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Disable deleting logs through admin."""
        return False