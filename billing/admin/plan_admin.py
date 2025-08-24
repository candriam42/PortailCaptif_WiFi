"""
Plan Admin for Captive Portal.

This module defines the admin interface for the Plan model.

TODO:
- Implement PlanAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from billing.models import Plan


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    """
    Admin configuration for Plan model.
    
    Customizes the admin interface for the Plan model.
    """
    
    # TODO: Implement PlanAdmin configuration
    list_display = ['name', 'price', 'duration_days', 'max_devices', 'quota_data_mb']
    list_filter = ['duration_days', 'max_devices']
    search_fields = ['name']
    ordering = ['price']
    
    # TODO: Add custom actions for plan management