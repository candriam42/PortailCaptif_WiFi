"""
Voucher Admin for Captive Portal.

This module defines the admin interface for the Voucher model.

TODO:
- Implement VoucherAdmin class
- Add custom filters and actions
- Implement field customization
- Add search fields
"""

from django.contrib import admin

from access.models import Voucher, VoucherUsage


class VoucherUsageInline(admin.TabularInline):
    """Inline admin for VoucherUsage model."""
    model = VoucherUsage
    extra = 0
    readonly_fields = ['user', 'device', 'used_at']
    can_delete = False


@admin.register(Voucher)
class VoucherAdmin(admin.ModelAdmin):
    """
    Admin configuration for Voucher model.
    
    Customizes the admin interface for the Voucher model.
    """
    
    # TODO: Implement VoucherAdmin configuration
    list_display = ['code', 'created_by', 'used_count', 'max_use', 'quota_data_mb', 
                   'quota_duration_min', 'is_active', 'expires_at', 'created_at']
    list_filter = ['is_active', 'created_at', 'expires_at']
    search_fields = ['code', 'created_by__email']
    ordering = ['-created_at']
    readonly_fields = ['code', 'created_at']
    inlines = [VoucherUsageInline]
    
    # TODO: Add custom actions for voucher management
    actions = ['activate_vouchers', 'deactivate_vouchers', 'generate_bulk_vouchers']
    
    def activate_vouchers(self, request, queryset):
        """Activate selected vouchers."""
        # TODO: Implement action to activate vouchers
        pass
    
    def deactivate_vouchers(self, request, queryset):
        """Deactivate selected vouchers."""
        # TODO: Implement action to deactivate vouchers
        pass
    
    def generate_bulk_vouchers(self, request, queryset):
        """Generate multiple vouchers in bulk."""
        # TODO: Implement action to generate bulk vouchers
        pass