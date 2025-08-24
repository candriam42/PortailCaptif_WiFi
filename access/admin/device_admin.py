"""
Device Admin for Captive Portal.

This module defines the admin interface for the Device model.

TODO:
- Implement DeviceAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from access.models import Device


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    """
    Admin configuration for Device model.
    
    Customizes the admin interface for the Device model.
    """
    
    # TODO: Implement DeviceAdmin configuration
    list_display = ['mac_address', 'user', 'ip_address', 'status', 'connected_at', 'disconnected_at']
    list_filter = ['status', 'connected_at', 'disconnected_at']
    search_fields = ['mac_address', 'ip_address', 'user__email']
    ordering = ['-connected_at']
    
    # TODO: Add custom actions for device management
    actions = ['make_online', 'make_offline', 'block_devices']
    
    def make_online(self, request, queryset):
        """Mark selected devices as online."""
        # TODO: Implement action to mark devices as online
        pass
    
    def make_offline(self, request, queryset):
        """Mark selected devices as offline."""
        # TODO: Implement action to mark devices as offline
        pass
    
    def block_devices(self, request, queryset):
        """Block selected devices."""
        # TODO: Implement action to block devices
        pass