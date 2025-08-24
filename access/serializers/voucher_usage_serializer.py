"""
Voucher Usage Serializer for Captive Portal.

This module defines serializers for the VoucherUsage model.

TODO:
- Implement VoucherUsageSerializer for full model
- Add VoucherUseSerializer for recording voucher usage
- Implement field validation
"""

"""
Voucher Usage Serializer for Captive Portal.

This module defines serializers for the VoucherUsage model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from access.models import VoucherUsage, Voucher, Device
from access.serializers.voucher_serializer import VoucherSerializer
from access.serializers.device_serializer import DeviceSerializer
from accounts.serializers.user_serializer import UserListSerializer


class VoucherUsageSerializer(serializers.ModelSerializer):
    """
    Serializer for VoucherUsage model.
    
    This serializer is used for voucher usage management operations.
    
    Permissions:
    - Read: Admin users can read all voucher usages, users can read their own
    - Write: System operations only, not directly modifiable by users
    """
    
    voucher_details = VoucherSerializer(source='voucher', read_only=True)
    device_details = DeviceSerializer(source='device', read_only=True)
    user_details = UserListSerializer(source='user', read_only=True)
    data_usage_mb = serializers.SerializerMethodField()
    time_usage_minutes = serializers.SerializerMethodField()
    data_usage_percentage = serializers.SerializerMethodField()
    time_usage_percentage = serializers.SerializerMethodField()
    
    def get_data_usage_mb(self, obj):
        """Get the data usage in megabytes."""
        return round(obj.get_data_usage_mb(), 2)
    
    def get_time_usage_minutes(self, obj):
        """Get the time usage in minutes."""
        return round(obj.get_time_usage_minutes(), 2)
    
    def get_data_usage_percentage(self, obj):
        """Get the percentage of data quota used."""
        return round(obj.get_data_usage_percentage(), 2)
    
    def get_time_usage_percentage(self, obj):
        """Get the percentage of time quota used."""
        return round(obj.get_time_usage_percentage(), 2)
    
    class Meta:
        model = VoucherUsage
        fields = [
            'id', 'voucher', 'voucher_details', 'user', 'user_details',
            'device', 'device_details', 'used_at', 'data_used_bytes',
            'time_used_seconds', 'is_active', 'ip_address',
            'data_usage_mb', 'time_usage_minutes',
            'data_usage_percentage', 'time_usage_percentage'
        ]
        read_only_fields = [
            'id', 'used_at', 'data_usage_mb', 'time_usage_minutes',
            'data_usage_percentage', 'time_usage_percentage'
        ]
    
    def validate(self, data):
        """
        Validate the complete voucher usage data.
        
        Args:
            data: Voucher usage data to validate
            
        Returns:
            dict: Validated voucher usage data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Check if voucher is valid
        if 'voucher' in data:
            voucher = data['voucher']
            
            if not voucher.is_valid():
                if voucher.is_expired():
                    raise serializers.ValidationError({
                        'voucher': _("This voucher has expired.")
                    })
                elif voucher.has_reached_max_use():
                    raise serializers.ValidationError({
                        'voucher': _("This voucher has reached its maximum usage limit.")
                    })
                elif not voucher.is_active:
                    raise serializers.ValidationError({
                        'voucher': _("This voucher is inactive.")
                    })
        
        # Check if device belongs to user
        if 'device' in data and 'user' in data:
            device = data['device']
            user = data['user']
            
            if device.user.id != user.id:
                raise serializers.ValidationError({
                    'device': _("This device does not belong to the specified user.")
                })
        
        # Check if this device has already used this voucher
        if 'voucher' in data and 'device' in data:
            voucher = data['voucher']
            device = data['device']
            
            # Skip for updates
            if not self.instance:
                if VoucherUsage.objects.filter(voucher=voucher, device=device).exists():
                    raise serializers.ValidationError({
                        'device': _("This device has already used this voucher.")
                    })
            
            # Check if device count for this voucher has reached the limit
            if not self.instance:
                device_count = VoucherUsage.objects.filter(voucher=voucher).values('device').distinct().count()
                if device_count >= voucher.max_devices:
                    raise serializers.ValidationError({
                        'voucher': _("This voucher has reached its maximum device limit (%(max)d).") % {
                            'max': voucher.max_devices
                        }
                    })
        
        return data


class VoucherUsageUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating voucher usage data.
    
    This serializer is used when updating usage metrics for a voucher.
    
    Permissions:
    - Update: System operations only, not directly modifiable by users
    """
    
    class Meta:
        model = VoucherUsage
        fields = ['data_used_bytes', 'time_used_seconds', 'is_active']
    
    def validate_data_used_bytes(self, value):
        """
        Validate data usage.
        
        Args:
            value: Data usage in bytes to validate
            
        Returns:
            int: Validated data usage
            
        Raises:
            serializers.ValidationError: If data usage is negative
        """
        if value < 0:
            raise serializers.ValidationError(_("Data usage cannot be negative."))
        return value
    
    def validate_time_used_seconds(self, value):
        """
        Validate time usage.
        
        Args:
            value: Time usage in seconds to validate
            
        Returns:
            int: Validated time usage
            
        Raises:
            serializers.ValidationError: If time usage is negative
        """
        if value < 0:
            raise serializers.ValidationError(_("Time usage cannot be negative."))
        return value


class UserVoucherUsageSerializer(serializers.ModelSerializer):
    """
    Serializer for displaying a user's voucher usage.
    
    This serializer is used for users to view their voucher usage history.
    
    Permissions:
    - Read: Users can read their own voucher usage history
    """
    
    voucher_code = serializers.SerializerMethodField()
    data_usage_mb = serializers.SerializerMethodField()
    time_usage_minutes = serializers.SerializerMethodField()
    data_quota_mb = serializers.SerializerMethodField()
    time_quota_minutes = serializers.SerializerMethodField()
    
    def get_voucher_code(self, obj):
        """Get the voucher code."""
        return obj.voucher.code
    
    def get_data_usage_mb(self, obj):
        """Get the data usage in megabytes."""
        return round(obj.get_data_usage_mb(), 2)
    
    def get_time_usage_minutes(self, obj):
        """Get the time usage in minutes."""
        return round(obj.get_time_usage_minutes(), 2)
    
    def get_data_quota_mb(self, obj):
        """Get the data quota in megabytes."""
        return obj.voucher.quota_data_mb
    
    def get_time_quota_minutes(self, obj):
        """Get the time quota in minutes."""
        return obj.voucher.quota_duration_min
    
    class Meta:
        model = VoucherUsage
        fields = [
            'id', 'voucher_code', 'used_at', 'data_usage_mb',
            'time_usage_minutes', 'data_quota_mb', 'time_quota_minutes',
            'is_active'
        ]
        read_only_fields = fields
