"""
Subscription Admin for Captive Portal.

This module defines the admin interface for the Subscription model.

TODO:
- Implement SubscriptionAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from billing.models import Subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """
    Admin configuration for Subscription model.
    
    Customizes the admin interface for the Subscription model.
    """
    
    # TODO: Implement SubscriptionAdmin configuration
    list_display = ['id', 'user', 'plan', 'start_date', 'end_date', 'is_active', 'status']
    list_filter = ['is_active', 'status', 'start_date', 'end_date']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'start_date'
    
    # TODO: Add custom actions for subscription management