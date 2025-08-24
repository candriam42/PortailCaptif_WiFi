"""
Audit Event Admin for Captive Portal.

This module defines the admin interface for the AuditEvent model.

TODO:
- Implement AuditEventAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from audit.models import AuditEvent


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    """
    Admin configuration for AuditEvent model.
    
    Customizes the admin interface for the AuditEvent model.
    """
    
    # TODO: Implement AuditEventAdmin configuration
    list_display = ['id', 'event_type', 'user', 'resource_type', 'action', 'created_at']
    list_filter = ['event_type', 'resource_type', 'action', 'created_at']
    search_fields = ['user__email', 'event_type', 'resource_type', 'action', 'details', 'ip_address']
    readonly_fields = ['event_type', 'user', 'resource_type', 'resource_id', 'action', 'details', 'ip_address', 'created_at']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
    
    def has_add_permission(self, request):
        """Disable adding audit events through admin."""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Disable changing audit events through admin."""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Disable deleting audit events through admin."""
        return False