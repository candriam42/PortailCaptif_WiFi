"""
Device Serializer for Captive Portal.

This module defines serializers for the Device model.

TODO:
- Implement DeviceSerializer for full model
- Add DeviceCreateSerializer for device creation
- Implement DeviceUpdateSerializer for device updates
- Add field validation (MAC address, IP address)
"""

"""
Device Serializer for Captive Portal.

This module defines serializers for the Device model, handling CRUD operations
with appropriate validations and permission controls.
"""

import re
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from access.models import Device
from accounts.serializers.user_serializer import UserListSerializer


class DeviceSerializer(serializers.ModelSerializer):
    """
    Serializer for Device model.
    
    This serializer is used for device management operations.
    
    Permissions:
    - Read: Users can read their own devices, admins can read any device
    - Write: Users can update their own devices, admins can update any device
    """
    
    user_details = UserListSerializer(source='user', read_only=True)
    is_online = serializers.SerializerMethodField()
    connection_duration = serializers.SerializerMethodField()
    data_usage_mb = serializers.SerializerMethodField()
    
    def get_is_online(self, obj):
        """Check if the device is online."""
        return obj.is_online()
    
    def get_connection_duration(self, obj):
        """Get the connection duration as a string."""
        duration = obj.get_connection_duration()
        if not duration:
            return None
        
        # Format duration as "X hours Y minutes"
        total_seconds = duration.total_seconds()
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        
        if hours > 0:
            return _("%(hours)d hours %(minutes)d minutes") % {'hours': hours, 'minutes': minutes}
        else:
            return _("%(minutes)d minutes") % {'minutes': minutes}
    
    def get_data_usage_mb(self, obj):
        """Get the data usage in megabytes."""
        return round(obj.get_data_usage_mb(), 2)
    
    class Meta:
        model = Device
        fields = [
            'id', 'user', 'user_details', 'mac_address', 'ip_address',
            'hostname', 'device_type', 'user_agent', 'status',
            'is_online', 'connected_at', 'disconnected_at',
            'last_activity', 'data_used_bytes', 'data_usage_mb',
            'connection_duration', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'is_online', 'connected_at', 'disconnected_at',
            'last_activity', 'data_used_bytes', 'data_usage_mb',
            'connection_duration', 'created_at', 'updated_at'
        ]
    
        def validate_mac_address(self, value):
        """
        Validate MAC address format.
        
        Args:
            value: MAC address to validate
            
        Returns:
            str: Validated MAC address
            
        Raises:
            serializers.ValidationError: If MAC address format is invalid or already in use
        """
        # Check if MAC address is being updated and is different
        if self.instance and self.instance.mac_address == value:
            return value
            
        # Check if MAC address is already in use
        if Device.objects.filter(mac_address=value).exists():
            raise serializers.ValidationError(_("This MAC address is already registered."))
            
        # Validate MAC address format
        pattern = r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$|^([0-9A-Fa-f]{12})$'
        if not re.match(pattern, value):
            raise serializers.ValidationError(
                _("Invalid MAC address format. Use format like 00:11:22:33:44:55 or 00-11-22-33-44-55.")
            )
            
        # Normalize MAC address format to lowercase and consistent format (00:11:22:33:44:55)
        if value:
            # Remove all non-hexadecimal characters
            mac = re.sub(r'[^0-9a-fA-F]', '', value)
            
            # Check length
            if len(mac) != 12:
                raise serializers.ValidationError(
                    _("MAC address must contain exactly 12 hexadecimal characters.")
                )
                
            # Format as 00:11:22:33:44:55
            return ':'.join([mac[i:i+2].lower() for i in range(0, 12, 2)])
            
        return value
    
    def validate_ip_address(self, value):
        """
        Validate IP address format.
        
        Args:
            value: IP address to validate
            
        Returns:
            str: Validated IP address or None
            
        Raises:
            serializers.ValidationError: If IP address format is invalid
        """
        if not value:
            return None
            
        # Django's GenericIPAddressField handles basic validation
        return value
    
    def validate_user(self, value):
        """
        Validate user for the device.
        
        Args:
            value: User to validate
            
        Returns:
            User: Validated user
            
        Raises:
            serializers.ValidationError: If user has reached their device limit
        """
        # For new devices, check if user has reached their device limit
        if not self.instance:
            # Get user's active subscription
            active_subscription = value.subscriptions.filter(
                is_active=True,
                status='active'
            ).first()
            
            if active_subscription:
                # Get max devices from plan
                max_devices = active_subscription.plan.max_devices
                
                # Get current device count
                current_devices = Device.objects.filter(user=value).count()
                
                if current_devices >= max_devices:
                    raise serializers.ValidationError(
                        _("User has reached the maximum number of devices (%(max)d) allowed by their subscription plan.") % {
                            'max': max_devices
                        }
                    )
            else:
                # If no active subscription, check if they're allowed any devices
                # This depends on your business logic - for example, maybe guests are allowed 1 device
                # without a subscription
                if not value.is_guest() and not value.is_admin_user() and not value.is_superadmin():
                    raise serializers.ValidationError(
                        _("User must have an active subscription to register devices.")
                    )
        
        return value


class DeviceCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating devices.
    
    This serializer is used when registering a new device.
    
    Permissions:
    - Create: Users can register devices for themselves, admins can register for any user
    """
    
    class Meta:
        model = Device
        fields = [
            'user', 'mac_address', 'ip_address', 
            'hostname', 'device_type', 'user_agent'
        ]
        extra_kwargs = {
            'mac_address': {'required': True},
        }
    
    def validate_mac_address(self, value):
        """
        Validate MAC address format and uniqueness.
        
        Args:
            value: MAC address to validate
            
        Returns:
            str: Validated MAC address
            
        Raises:
            serializers.ValidationError: If MAC address format is invalid or already in use
        """
        # Check if MAC address is already in use
        if Device.objects.filter(mac_address=value).exists():
            raise serializers.ValidationError(_("This MAC address is already registered."))
            
        # Validate MAC address format
        pattern = r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$|^([0-9A-Fa-f]{12})$'
        if not re.match(pattern, value):
            raise serializers.ValidationError(
                _("Invalid MAC address format. Use format like 00:11:22:33:44:55 or 00-11-22-33-44-55.")
            )
            
        # Normalize MAC address format to lowercase and consistent format (00:11:22:33:44:55)
        if value:
            # Remove all non-hexadecimal characters
            mac = re.sub(r'[^0-9a-fA-F]', '', value)
            
            # Check length
            if len(mac) != 12:
                raise serializers.ValidationError(
                    _("MAC address must contain exactly 12 hexadecimal characters.")
                )
                
            # Format as 00:11:22:33:44:55
            return ':'.join([mac[i:i+2].lower() for i in range(0, 12, 2)])
            
        return value
    
    def validate_user(self, value):
        """
        Validate user for the device.
        
        Args:
            value: User to validate
            
        Returns:
            User: Validated user
            
        Raises:
            serializers.ValidationError: If user has reached their device limit
        """
        # Get user's active subscription
        active_subscription = value.subscriptions.filter(
            is_active=True,
            status='active'
        ).first()
        
        if active_subscription:
            # Get max devices from plan
            max_devices = active_subscription.plan.max_devices
            
            # Get current device count
            current_devices = Device.objects.filter(user=value).count()
            
            if current_devices >= max_devices:
                raise serializers.ValidationError(
                    _("User has reached the maximum number of devices (%(max)d) allowed by their subscription plan.") % {
                        'max': max_devices
                    }
                )
        else:
            # If no active subscription, check if they're allowed any devices
            # This depends on your business logic - for example, maybe guests are allowed 1 device
            # without a subscription
            if not value.is_guest() and not value.is_admin_user() and not value.is_superadmin():
                raise serializers.ValidationError(
                    _("User must have an active subscription to register devices.")
                )
        
        return value
    
    def create(self, validated_data):
        """
        Create a new device with default status and timestamps.
        
        Args:
            validated_data: Validated data for device creation
            
        Returns:
            Device: Created device object
        """
        # Set default values for new devices
        validated_data['status'] = Device.STATUS_OFFLINE
        validated_data['created_at'] = timezone.now()
        
        return super().create(validated_data)


class DeviceConnectionSerializer(serializers.Serializer):
    """
    Serializer for device connection/disconnection.
    
    This serializer is used when a device connects to or disconnects from the network.
    
    Permissions:
    - Create: Users can connect/disconnect their own devices
    """
    
    mac_address = serializers.CharField(
        required=True,
        help_text=_('MAC address of the device')
    )
    ip_address = serializers.IPAddressField(
        required=False,
        help_text=_('IP address of the device (required for connection)')
    )
    
    def validate_mac_address(self, value):
        """
        Validate MAC address format and existence.
        
        Args:
            value: MAC address to validate
            
        Returns:
            str: Validated MAC address
            
        Raises:
            serializers.ValidationError: If MAC address format is invalid or not found
        """
        # Normalize MAC address format
        if value:
            # Remove all non-hexadecimal characters
            mac = re.sub(r'[^0-9a-fA-F]', '', value)
            
            # Check length
            if len(mac) != 12:
                raise serializers.ValidationError(
                    _("MAC address must contain exactly 12 hexadecimal characters.")
                )
                
            # Format as 00:11:22:33:44:55
            formatted_mac = ':'.join([mac[i:i+2].lower() for i in range(0, 12, 2)])
            
            # Check if device exists
            try:
                Device.objects.get(mac_address=formatted_mac)
            except Device.DoesNotExist:
                raise serializers.ValidationError(_("Device with this MAC address not found."))
                
            return formatted_mac
            
        return value
    
    def validate(self, data):
        """
        Validate the connection/disconnection data.
        
        Args:
            data: Connection/disconnection data to validate
            
        Returns:
            dict: Validated connection/disconnection data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Check if this is a connection request (context will indicate operation)
        is_connection = self.context.get('operation') == 'connect'
        
        # For connection, require IP address
        if is_connection and not data.get('ip_address'):
            raise serializers.ValidationError({
                'ip_address': _("IP address is required for connection.")
            })
        
        return data


class UserDeviceListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing a user's devices.
    
    This serializer is used for displaying a user's device list.
    
    Permissions:
    - Read: Users can list their own devices, admins can list any user's devices
    """
    
    is_online = serializers.SerializerMethodField()
    data_usage_mb = serializers.SerializerMethodField()
    
    def get_is_online(self, obj):
        """Check if the device is online."""
        return obj.is_online()
    
    def get_data_usage_mb(self, obj):
        """Get the data usage in megabytes."""
        return round(obj.get_data_usage_mb(), 2)
    
    class Meta:
        model = Device
        fields = [
            'id', 'mac_address', 'hostname', 'device_type',
            'status', 'is_online', 'connected_at', 
            'data_usage_mb', 'created_at'
        ]
        read_only_fields = fields
