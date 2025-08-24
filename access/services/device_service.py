"""
Device Service for Captive Portal.

This module provides services for device management.

TODO:
- Implement device registration and management
- Add device validation
- Implement device connection tracking
- Add device status management
"""

"""
Device Service for Captive Portal.

This module provides services for device management, including
device registration, connection, and disconnection.
"""

import logging
import re
from typing import Dict, Tuple, Optional, Union, List, Any

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from access.models import Device
from accounts.models import User
from billing.services.subscription_service import SubscriptionService
from audit.services.audit_service import AuditService

logger = logging.getLogger('captive_portal')


class DeviceService:
    """
    Service for device management.
    
    This service handles all device-related functionality including
    registration, connection, disconnection, and blocking. It ensures
    that devices are properly tracked and managed.
    """
    
    @classmethod
    @transaction.atomic
    def register_device(cls, user_id: int, mac_address: str, ip_address: Optional[str] = None,
                       hostname: Optional[str] = None, device_type: Optional[str] = None,
                       user_agent: Optional[str] = None) -> Tuple[bool, Union[Device, str]]:
        """
        Register a new device for a user.
        
        Args:
            user_id: ID of the user to register device for
            mac_address: MAC address of the device
            ip_address: Optional IP address of the device
            hostname: Optional hostname of the device
            device_type: Optional type of device
            user_agent: Optional user agent string
            
        Returns:
            Tuple containing:
                - Success flag (True if registration successful)
                - Device object if successful, error message if failed
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Normalize MAC address
            mac_address = cls.normalize_mac_address(mac_address)
            if not mac_address:
                return False, _("Invalid MAC address format.")
            
            # Check if device with this MAC address already exists
            existing_device = Device.objects.filter(mac_address=mac_address).first()
            if existing_device:
                if existing_device.user.id == user.id:
                    return False, _("You have already registered this device.")
                else:
                    return False, _("This device is already registered to another user.")
            
            # Check if user has reached their device limit
            user_device_count = Device.objects.filter(user=user).count()
            
            # Get user's active subscription
            active_subscription = SubscriptionService.get_active_subscription(user.id)
            
            # Check device limit based on subscription
            if active_subscription:
                                max_devices = active_subscription.plan.max_devices
                
                if user_device_count >= max_devices:
                    return False, _("You have reached the maximum number of devices allowed by your subscription (%(max)d).") % {'max': max_devices}
            else:
                # If no active subscription, apply default limit
                # Guest users can have 1 device, regular users without subscription can't register devices
                if user.role and user.role.name == 'guest':
                    max_devices = 1
                else:
                    return False, _("You need an active subscription to register devices.")
                
                if user_device_count >= max_devices:
                    return False, _("You have reached the maximum number of devices allowed (%(max)d).") % {'max': max_devices}
            
            # Detect device type from user agent if not provided
            if not device_type and user_agent:
                device_type = cls.detect_device_type(user_agent)
            
            # Create the device
            device = Device.objects.create(
                user=user,
                mac_address=mac_address,
                ip_address=ip_address,
                hostname=hostname,
                device_type=device_type,
                user_agent=user_agent,
                status=Device.STATUS_OFFLINE,
                data_used_bytes=0
            )
            
            # Log the device registration
            AuditService.record_data_modification(
                user=user,
                action='device_registration',
                resource_type='device',
                resource_id=str(device.id),
                ip_address=ip_address,
                details={
                    "mac_address": mac_address,
                    "device_type": device_type
                }
            )
            
            return True, device
            
        except Exception as e:
            logger.error(f"Device registration error: {str(e)}", exc_info=True)
            return False, _("An error occurred while registering the device. Please try again.")
    
    @classmethod
    @transaction.atomic
    def connect_device(cls, mac_address: str, ip_address: str, user_agent: Optional[str] = None) -> Tuple[bool, Union[Device, str]]:
        """
        Connect a device to the network.
        
        Args:
            mac_address: MAC address of the device to connect
            ip_address: IP address of the device
            user_agent: Optional user agent string
            
        Returns:
            Tuple containing:
                - Success flag (True if connection successful)
                - Device object if successful, error message if failed
        """
        try:
            # Normalize MAC address
            mac_address = cls.normalize_mac_address(mac_address)
            if not mac_address:
                return False, _("Invalid MAC address format.")
            
            # Check if device exists
            try:
                device = Device.objects.get(mac_address=mac_address)
            except Device.DoesNotExist:
                return False, _("Device not found. Please register the device first.")
            
            # Check if device is blocked
            if device.status == Device.STATUS_BLOCKED:
                return False, _("This device has been blocked from connecting to the network.")
            
            # Get user's active subscription
            user = device.user
            active_subscription = SubscriptionService.get_active_subscription(user.id)
            
            # Check if user has an active subscription (unless they're a guest or admin)
            is_exempt = user.role and (user.role.name in ['guest', 'admin', 'superadmin'])
            if not is_exempt and not active_subscription:
                return False, _("You need an active subscription to connect devices to the network.")
            
            # Update device connection
            now = timezone.now()
            device.ip_address = ip_address
            device.status = Device.STATUS_ONLINE
            device.connected_at = now
            device.last_activity = now
            
            # Update user agent if provided
            if user_agent:
                device.user_agent = user_agent
                # Update device type if not already set
                if not device.device_type:
                    device.device_type = cls.detect_device_type(user_agent)
            
            device.save()
            
            # Log the device connection
            AuditService.record_data_modification(
                user=user,
                action='device_connection',
                resource_type='device',
                resource_id=str(device.id),
                ip_address=ip_address,
                details={
                    "mac_address": mac_address
                }
            )
            
            return True, device
            
        except Exception as e:
            logger.error(f"Device connection error: {str(e)}", exc_info=True)
            return False, _("An error occurred while connecting the device. Please try again.")
    
    @classmethod
    @transaction.atomic
    def disconnect_device(cls, mac_address: str, ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Disconnect a device from the network.
        
        Args:
            mac_address: MAC address of the device to disconnect
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if disconnection successful)
                - Success/error message
        """
        try:
            # Normalize MAC address
            mac_address = cls.normalize_mac_address(mac_address)
            if not mac_address:
                return False, _("Invalid MAC address format.")
            
            # Check if device exists
            try:
                device = Device.objects.get(mac_address=mac_address)
            except Device.DoesNotExist:
                return False, _("Device not found.")
            
            # Check if device is connected
            if device.status != Device.STATUS_ONLINE:
                return False, _("Device is not currently connected.")
            
            # Update device status
            now = timezone.now()
            device.status = Device.STATUS_OFFLINE
            device.disconnected_at = now
            device.last_activity = now
            device.save()
            
            # Log the device disconnection
            AuditService.record_data_modification(
                user=device.user,
                action='device_disconnection',
                resource_type='device',
                resource_id=str(device.id),
                ip_address=ip_address,
                details={
                    "mac_address": mac_address
                }
            )
            
            return True, _("Device disconnected successfully.")
            
        except Exception as e:
            logger.error(f"Device disconnection error: {str(e)}", exc_info=True)
            return False, _("An error occurred while disconnecting the device. Please try again.")
    
    @classmethod
    @transaction.atomic
    def block_device(cls, device_id: int, blocked_by: User, reason: Optional[str] = None,
                    ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Block a device from connecting to the network.
        
        Args:
            device_id: ID of the device to block
            blocked_by: User blocking the device
            reason: Optional reason for blocking
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if blocking successful)
                - Success/error message
        """
        try:
            # Check permissions
            is_admin = blocked_by.is_superuser or (blocked_by.role and blocked_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can block devices.")
            
            # Check if device exists
            try:
                device = Device.objects.get(id=device_id)
            except Device.DoesNotExist:
                return False, _("Device not found.")
            
            # Check if device is already blocked
            if device.status == Device.STATUS_BLOCKED:
                return False, _("Device is already blocked.")
            
            # Block the device
            now = timezone.now()
            device.status = Device.STATUS_BLOCKED
            
            # If device was connected, set disconnected_at
            if device.status == Device.STATUS_ONLINE:
                device.disconnected_at = now
                
            device.last_activity = now
            device.save()
            
            # Log the device blocking
            AuditService.record_data_modification(
                user=blocked_by,
                action='device_blocking',
                resource_type='device',
                resource_id=str(device.id),
                ip_address=ip_address,
                details={
                    "mac_address": device.mac_address,
                    "reason": reason or "Not specified"
                }
            )
            
            return True, _("Device blocked successfully.")
            
        except Exception as e:
            logger.error(f"Device blocking error: {str(e)}", exc_info=True)
            return False, _("An error occurred while blocking the device. Please try again.")
    
    @classmethod
    @transaction.atomic
    def unblock_device(cls, device_id: int, unblocked_by: User, 
                      ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Unblock a previously blocked device.
        
        Args:
            device_id: ID of the device to unblock
            unblocked_by: User unblocking the device
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if unblocking successful)
                - Success/error message
        """
        try:
            # Check permissions
            is_admin = unblocked_by.is_superuser or (unblocked_by.role and unblocked_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can unblock devices.")
            
            # Check if device exists
            try:
                device = Device.objects.get(id=device_id)
            except Device.DoesNotExist:
                return False, _("Device not found.")
            
            # Check if device is blocked
            if device.status != Device.STATUS_BLOCKED:
                return False, _("Device is not currently blocked.")
            
            # Unblock the device
            device.status = Device.STATUS_OFFLINE
            device.last_activity = timezone.now()
            device.save()
            
            # Log the device unblocking
            AuditService.record_data_modification(
                user=unblocked_by,
                action='device_unblocking',
                resource_type='device',
                resource_id=str(device.id),
                ip_address=ip_address,
                details={
                    "mac_address": device.mac_address
                }
            )
            
            return True, _("Device unblocked successfully.")
            
        except Exception as e:
            logger.error(f"Device unblocking error: {str(e)}", exc_info=True)
            return False, _("An error occurred while unblocking the device. Please try again.")
    
    @classmethod
    @transaction.atomic
    def delete_device(cls, device_id: int, user: User, 
                     ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Delete a device.
        
        Args:
            device_id: ID of the device to delete
            user: User deleting the device
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if deletion successful)
                - Success/error message
        """
        try:
            # Check if device exists
            try:
                device = Device.objects.get(id=device_id)
            except Device.DoesNotExist:
                return False, _("Device not found.")
            
            # Check permissions
            is_admin = user.is_superuser or (user.role and user.role.is_admin_role())
            if device.user.id != user.id and not is_admin:
                return False, _("You don't have permission to delete this device.")
            
            # Save device info for logging
            device_info = {
                "id": device.id,
                "mac_address": device.mac_address,
                "user_id": device.user.id
            }
            
            # Delete the device
            device.delete()
            
            # Log the device deletion
            AuditService.record_data_modification(
                user=user,
                action='device_deletion',
                resource_type='device',
                resource_id=str(device_info["id"]),
                ip_address=ip_address,
                details=device_info
            )
            
            return True, _("Device deleted successfully.")
            
        except Exception as e:
            logger.error(f"Device deletion error: {str(e)}", exc_info=True)
            return False, _("An error occurred while deleting the device. Please try again.")
    
    @classmethod
    @transaction.atomic
    def update_device_usage(cls, mac_address: str, bytes_used: int) -> bool:
        """
        Update a device's data usage.
        
        Args:
            mac_address: MAC address of the device
            bytes_used: Number of bytes used
            
        Returns:
            True if update successful, False otherwise
        """
        try:
            # Normalize MAC address
            mac_address = cls.normalize_mac_address(mac_address)
            if not mac_address:
                return False
            
            # Check if device exists
            try:
                device = Device.objects.get(mac_address=mac_address)
            except Device.DoesNotExist:
                return False
            
            # Update data usage
            device.data_used_bytes += bytes_used
            device.last_activity = timezone.now()
            device.save(update_fields=['data_used_bytes', 'last_activity'])
            
            return True
            
        except Exception as e:
            logger.error(f"Device usage update error: {str(e)}", exc_info=True)
            return False
    
    @classmethod
    def get_user_devices(cls, user_id: int) -> List[Device]:
        """
        Get all devices for a user.
        
        Args:
            user_id: ID of the user to get devices for
            
        Returns:
            List of user's devices
        """
        try:
            return Device.objects.filter(user_id=user_id).order_by('-created_at')
        except Exception as e:
            logger.error(f"Error getting user devices: {str(e)}", exc_info=True)
            return []
    
    @classmethod
    def get_device_by_mac(cls, mac_address: str) -> Optional[Device]:
        """
        Get a device by its MAC address.
        
        Args:
            mac_address: MAC address of the device
            
        Returns:
            Device object if found, None otherwise
        """
        try:
            mac_address = cls.normalize_mac_address(mac_address)
            if not mac_address:
                return None
                
            return Device.objects.filter(mac_address=mac_address).first()
        except Exception as e:
            logger.error(f"Error getting device by MAC: {str(e)}", exc_info=True)
            return None
    
    @classmethod
    def get_device_status(cls, device_id: int) -> Dict[str, Any]:
        """
        Get the status of a device.
        
        Args:
            device_id: ID of the device
            
        Returns:
            Dictionary containing device status information
        """
        try:
            device = Device.objects.get(id=device_id)
            
            # Calculate connection duration if connected
            connection_duration = None
            if device.is_online() and device.connected_at:
                connection_duration = timezone.now() - device.connected_at
                connection_minutes = connection_duration.total_seconds() / 60
            else:
                connection_minutes = 0
            
            # Calculate data usage in MB
            data_usage_mb = device.data_used_bytes / (1024 * 1024)
            
            return {
                'id': device.id,
                'mac_address': device.mac_address,
                'ip_address': device.ip_address,
                'hostname': device.hostname,
                'device_type': device.device_type,
                'status': device.status,
                'status_display': device.get_status_display(),
                'is_online': device.is_online(),
                'is_blocked': device.is_blocked(),
                'connected_at': device.connected_at,
                'disconnected_at': device.disconnected_at,
                'last_activity': device.last_activity,
                'connection_minutes': round(connection_minutes, 2),
                'data_used_bytes': device.data_used_bytes,
                'data_usage_mb': round(data_usage_mb, 2),
                'created_at': device.created_at
            }
            
        except Device.DoesNotExist:
            return {'error': _("Device not found.")}
        except Exception as e:
            logger.error(f"Error getting device status: {str(e)}", exc_info=True)
            return {'error': _("An error occurred while getting device status.")}
    
    @staticmethod
    def normalize_mac_address(mac_address: str) -> Optional[str]:
        """
        Normalize a MAC address to lowercase colon-separated format.
        
        Args:
            mac_address: MAC address to normalize
            
        Returns:
            Normalized MAC address or None if invalid
        """
        if not mac_address:
            return None
            
        # Remove all non-hexadecimal characters
        mac = re.sub(r'[^0-9a-fA-F]', '', mac_address)
        
        # Check length
        if len(mac) != 12:
            return None
            
        # Format as 00:11:22:33:44:55
        return ':'.join([mac[i:i+2].lower() for i in range(0, 12, 2)])
    
    @staticmethod
    def detect_device_type(user_agent: str) -> str:
        """
        Detect the device type from a user agent string.
        
        Args:
            user_agent: User agent string
            
        Returns:
            Device type string
        """
        if not user_agent:
            return "unknown"
            
        user_agent = user_agent.lower()
        
        # Mobile detection
        mobile_patterns = ['android', 'iphone', 'ipad', 'ipod', 'windows phone', 'mobile']
        for pattern in mobile_patterns:
            if pattern in user_agent:
                if 'ipad' in user_agent:
                    return "tablet"
                elif 'android' in user_agent and 'mobile' not in user_agent:
                    return "tablet"
                else:
                    return "smartphone"
        
        # Tablet detection
        tablet_patterns = ['tablet', 'ipad', 'playbook', 'silk']
        for pattern in tablet_patterns:
            if pattern in user_agent:
                return "tablet"
        
        # Operating system detection
        if 'windows' in user_agent:
            return "pc"
        elif 'macintosh' in user_agent or 'mac os' in user_agent:
            return "mac"
        elif 'linux' in user_agent:
            return "pc"
        
        # If no match
        return "other"
