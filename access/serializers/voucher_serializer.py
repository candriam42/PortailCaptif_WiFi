"""
Voucher Serializer for Captive Portal.

This module defines serializers for the Voucher model.

TODO:
- Implement VoucherSerializer for full model
- Add VoucherCreateSerializer for voucher creation
- Implement VoucherValidateSerializer for voucher validation
- Add field validation
"""

"""
Voucher Serializer for Captive Portal.

This module defines serializers for the Voucher model, handling CRUD operations
with appropriate validations and permission controls.
"""

import random
import string
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from access.models import Voucher
from accounts.serializers.user_serializer import UserListSerializer


def generate_voucher_code():
    """
    Generate a random voucher code.
    
    Returns:
        str: Random 8-character voucher code
    """
    # Generate a random 8-character code with uppercase letters and digits
    chars = string.ascii_uppercase + string.digits
    # Avoid confusing characters like O and 0, I and 1
    chars = chars.replace('O', '').replace('0', '').replace('I', '').replace('1', '')
    return ''.join(random.choice(chars) for _ in range(8))


class VoucherSerializer(serializers.ModelSerializer):
    """
    Serializer for Voucher model.
    
    This serializer is used for voucher management operations.
    
    Permissions:
    - Read: Admin users can read all vouchers, users can read vouchers they created
    - Write: Admin users can create/update/delete vouchers
    """
    
    created_by_details = UserListSerializer(source='created_by', read_only=True)
    is_valid = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    remaining_uses = serializers.SerializerMethodField()
    expiry_status = serializers.SerializerMethodField()
    
    def get_is_valid(self, obj):
        """Check if the voucher is valid for use."""
        return obj.is_valid()
    
    def get_is_expired(self, obj):
        """Check if the voucher is expired."""
        return obj.is_expired()
    
    def get_remaining_uses(self, obj):
        """Get the number of remaining uses for the voucher."""
        return obj.get_remaining_uses()
    
    def get_expiry_status(self, obj):
        """Get the expiry status of the voucher."""
        return obj.get_expiry_status()
    
    class Meta:
        model = Voucher
        fields = [
            'id', 'code', 'created_by', 'created_by_details',
            'max_use', 'used_count', 'quota_data_mb',
            'quota_duration_min', 'max_devices', 'is_active',
            'expires_at', 'notes', 'is_valid', 'is_expired',
            'remaining_uses', 'expiry_status', 'created_at'
        ]
        read_only_fields = [
            'id', 'code', 'used_count', 'is_valid', 'is_expired',
            'remaining_uses', 'expiry_status', 'created_at'
        ]
    
    def validate_max_use(self, value):
        """
        Validate maximum uses.
        
        Args:
            value: Maximum uses to validate
            
        Returns:
            int: Validated maximum uses
            
        Raises:
            serializers.ValidationError: If maximum uses is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Maximum uses must be a positive number."))
        return value
    
    def validate_quota_data_mb(self, value):
        """
        Validate data quota.
        
        Args:
            value: Data quota in MB to validate
            
        Returns:
            int: Validated data quota
            
        Raises:
            serializers.ValidationError: If data quota is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Data quota must be a positive number of megabytes."))
        return value
    
    def validate_quota_duration_min(self, value):
        """
        Validate time quota.
        
        Args:
            value: Time quota in minutes to validate
            
        Returns:
            int: Validated time quota
            
        Raises:
            serializers.ValidationError: If time quota is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Time quota must be a positive number of minutes."))
        return value
    
    def validate_max_devices(self, value):
        """
        Validate maximum devices.
        
        Args:
            value: Maximum devices to validate
            
        Returns:
            int: Validated maximum devices
            
        Raises:
            serializers.ValidationError: If maximum devices is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Maximum devices must be a positive number."))
        return value
    
    def validate_expires_at(self, value):
        """
        Validate expiration date.
        
        Args:
            value: Expiration date to validate
            
        Returns:
            datetime: Validated expiration date
            
        Raises:
            serializers.ValidationError: If expiration date is in the past
        """
        now = timezone.now()
        if value < now:
            raise serializers.ValidationError(_("Expiration date must be in the future."))
        return value
    
    def create(self, validated_data):
        """
        Create a new voucher with a generated code.
        
        Args:
            validated_data: Validated data for voucher creation
            
        Returns:
            Voucher: Created voucher object
        """
        # Generate a unique voucher code
        code = generate_voucher_code()
        while Voucher.objects.filter(code=code).exists():
            code = generate_voucher_code()
            
        validated_data['code'] = code
        validated_data['used_count'] = 0
        
        # If expires_at is not provided, set a default (30 days)
        if 'expires_at' not in validated_data:
            validated_data['expires_at'] = timezone.now() + timezone.timedelta(days=30)
            
        return super().create(validated_data)


class VoucherCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating vouchers.
    
    This serializer is used when creating new vouchers.
    
    Permissions:
    - Create: Admin users can create vouchers
    """
    
    class Meta:
        model = Voucher
        fields = [
            'created_by', 'max_use', 'quota_data_mb',
            'quota_duration_min', 'max_devices', 
            'is_active', 'expires_at', 'notes'
        ]
        extra_kwargs = {
            'created_by': {'required': True},
            'max_use': {'required': True},
            'quota_data_mb': {'required': True},
            'quota_duration_min': {'required': True},
            'max_devices': {'required': True},
            'is_active': {'default': True},
            'expires_at': {'required': False},
        }
    
    def validate_max_use(self, value):
        """
        Validate maximum uses.
        
        Args:
            value: Maximum uses to validate
            
        Returns:
            int: Validated maximum uses
            
        Raises:
            serializers.ValidationError: If maximum uses is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Maximum uses must be a positive number."))
        return value
    
    def validate_quota_data_mb(self, value):
        """
        Validate data quota.
        
        Args:
            value: Data quota in MB to validate
            
        Returns:
            int: Validated data quota
            
        Raises:
            serializers.ValidationError: If data quota is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Data quota must be a positive number of megabytes."))
        return value
    
    def validate_quota_duration_min(self, value):
        """
        Validate time quota.
        
        Args:
            value: Time quota in minutes to validate
            
        Returns:
            int: Validated time quota
            
        Raises:
            serializers.ValidationError: If time quota is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Time quota must be a positive number of minutes."))
        return value
    
    def validate_max_devices(self, value):
        """
        Validate maximum devices.
        
        Args:
            value: Maximum devices to validate
            
        Returns:
            int: Validated maximum devices
            
        Raises:
            serializers.ValidationError: If maximum devices is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Maximum devices must be a positive number."))
        return value
    
    def validate_expires_at(self, value):
        """
        Validate expiration date.
        
        Args:
            value: Expiration date to validate
            
        Returns:
            datetime: Validated expiration date
            
        Raises:
            serializers.ValidationError: If expiration date is in the past
        """
        now = timezone.now()
        if value < now:
            raise serializers.ValidationError(_("Expiration date must be in the future."))
        return value
    
    def create(self, validated_data):
        """
        Create a new voucher with a generated code.
        
        Args:
            validated_data: Validated data for voucher creation
            
        Returns:
            Voucher: Created voucher object
        """
        # Generate a unique voucher code
        code = generate_voucher_code()
        while Voucher.objects.filter(code=code).exists():
            code = generate_voucher_code()
            
        validated_data['code'] = code
        validated_data['used_count'] = 0
        
        # If expires_at is not provided, set a default (30 days)
        if 'expires_at' not in validated_data:
            validated_data['expires_at'] = timezone.now() + timezone.timedelta(days=30)
            
        return super().create(validated_data)


class VoucherValidateSerializer(serializers.Serializer):
    """
    Serializer for validating vouchers.
    
    This serializer is used to validate a voucher code before use.
    
    Permissions:
    - Create: Any user can validate a voucher code
    """
    
    code = serializers.CharField(
        required=True,
        help_text=_('Voucher code to validate')
    )
    
    def validate_code(self, value):
        """
        Validate voucher code format and existence.
        
        Args:
            value: Voucher code to validate
            
        Returns:
            str: Validated voucher code
            
        Raises:
            serializers.ValidationError: If voucher code is invalid or not found
        """
        # Convert to uppercase for consistency
        value = value.upper()
        
        # Check if voucher exists
        try:
            voucher = Voucher.objects.get(code=value)
        except Voucher.DoesNotExist:
            raise serializers.ValidationError(_("Voucher with this code not found."))
            
        # Check if voucher is valid
        if not voucher.is_valid():
            if voucher.is_expired():
                raise serializers.ValidationError(_("This voucher has expired."))
            elif voucher.has_reached_max_use():
                raise serializers.ValidationError(_("This voucher has reached its maximum usage limit."))
            elif not voucher.is_active:
                raise serializers.ValidationError(_("This voucher is inactive."))
                
        return value


class VoucherUseSerializer(serializers.Serializer):
    """
    Serializer for using vouchers.
    
    This serializer is used when a user uses a voucher for network access.
    
    Permissions:
    - Create: Any user can use a valid voucher
    """
    
    code = serializers.CharField(
        required=True,
        help_text=_('Voucher code to use')
    )
    device_id = serializers.IntegerField(
        required=True,
        help_text=_('ID of the device to use the voucher with')
    )
    
    def validate_code(self, value):
        """
        Validate voucher code format and validity.
        
        Args:
            value: Voucher code to validate
            
        Returns:
            str: Validated voucher code
            
        Raises:
            serializers.ValidationError: If voucher code is invalid
        """
        # Convert to uppercase for consistency
        value = value.upper()
        
        # Check if voucher exists
        try:
            voucher = Voucher.objects.get(code=value)
        except Voucher.DoesNotExist:
            raise serializers.ValidationError(_("Voucher with this code not found."))
            
        # Check if voucher is valid
        if not voucher.is_valid():
            if voucher.is_expired():
                raise serializers.ValidationError(_("This voucher has expired."))
            elif voucher.has_reached_max_use():
                raise serializers.ValidationError(_("This voucher has reached its maximum usage limit."))
            elif not voucher.is_active:
                raise serializers.ValidationError(_("This voucher is inactive."))
                
        return value
    
    def validate_device_id(self, value):
        """
        Validate device ID.
        
        Args:
            value: Device ID to validate
            
        Returns:
            int: Validated device ID
            
        Raises:
            serializers.ValidationError: If device ID is invalid or not found
        """
        from access.models import Device
        
        # Check if device exists
        try:
            device = Device.objects.get(id=value)
        except Device.DoesNotExist:
            raise serializers.ValidationError(_("Device with this ID not found."))
            
        # Check if device is blocked
        if device.is_blocked():
            raise serializers.ValidationError(_("This device is blocked and cannot use vouchers."))
            
        return value
    
    def validate(self, data):
        """
        Validate the complete voucher use data.
        
        Args:
            data: Voucher use data to validate
            
        Returns:
            dict: Validated voucher use data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        from access.models import Device, VoucherUsage
        
        code = data['code']
        device_id = data['device_id']
        
        # Get voucher and device
        voucher = Voucher.objects.get(code=code)
        device = Device.objects.get(id=device_id)
        
        # Check if this device has already used this voucher
        if VoucherUsage.objects.filter(voucher=voucher, device=device).exists():
            raise serializers.ValidationError({
                'device_id': _("This device has already used this voucher.")
            })
            
        # Check if device count for this voucher has reached the limit
        device_count = VoucherUsage.objects.filter(voucher=voucher).values('device').distinct().count()
        if device_count >= voucher.max_devices:
            raise serializers.ValidationError({
                'device_id': _("This voucher has reached its maximum device limit (%(max)d).") % {
                    'max': voucher.max_devices
                }
            })
            
        # Get the requesting user from the context
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            raise serializers.ValidationError(_("User information is required."))
            
        user = request.user
        
        # Check if the device belongs to the user
        if device.user.id != user.id:
            raise serializers.ValidationError({
                'device_id': _("This device does not belong to you.")
            })
            
        return data
