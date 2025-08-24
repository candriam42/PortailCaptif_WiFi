"""
Payment Admin for Captive Portal.

This module defines the admin interface for the Payment model.

TODO:
- Implement PaymentAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from billing.models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """
    Admin configuration for Payment model.
    
    Customizes the admin interface for the Payment model.
    """
    
    # TODO: Implement PaymentAdmin configuration
    list_display = ['id', 'user', 'subscription', 'amount', 'currency', 'payment_method', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'currency', 'created_at']
    search_fields = ['user__email', 'transaction_id']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    
    # TODO: Add custom actions for payment management