"""
Voucher Service for Captive Portal.

This module provides services for voucher management.

TODO:
- Implement voucher creation and management
- Add voucher code generation
- Implement voucher validation
- Add voucher usage tracking
"""

"""
Voucher Service for Captive Portal.

This module provides services for voucher management, including
voucher creation, validation, and usage. It handles the lifecycle
of access vouchers for guest users.
"""

import logging
import random
import string
from typing import Dict, Tuple, Optional, Union, List, Any

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from access.models import Voucher, VoucherUsage, Device
from accounts.models import User
from audit.services.audit_service import AuditService
from notifications.services.email_notification_service import EmailNotificationService

logger = logging.getLogger('captive_portal')


class VoucherService:
    """
    Service for voucher management.
    
    This service handles all voucher-related functionality including
    voucher creation, validation, and usage. It ensures that vouchers
    are properly managed and tracked throughout their lifecycle.
    """
    
    # Constants for voucher code generation
    CODE_LENGTH = 8
    CHARS = string.ascii_uppercase + string.digits
    # Avoid confusing characters
    CHARS = CHARS.replace('O', '').replace('0', '').replace('I', '').replace('1', '')
    
    @classmethod
    @transaction.atomic
    def create_voucher(cls, created_by: User, max_use: int, quota_data_mb: int,
                      quota_duration_min: int, max_devices: int = 1, expires_at: Optional[timezone.datetime] = None,
                      notes: str = "", is_active: bool = True, ip_address: Optional[str] = None) -> Tuple[bool, Union[Voucher, str]]:
        """
        Create a new voucher.
        
        Args:
            created_by: User creating the voucher
            max_use: Maximum number of times the voucher can be used
            quota_data_mb: Data quota in megabytes
            quota_duration_min: Time quota in minutes
            max_devices: Maximum number of devices that can use this voucher
            expires_at: Optional expiration date (defaults to 30 days from now)
            notes: Optional notes about the voucher
            is_active: Whether the voucher is active
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if voucher creation successful)
                - Voucher object if successful, error message if failed
        """
        try:
            # Check permissions
            is_admin = created_by.is_superuser or (created_by.role and created_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can create vouchers.")
            
            # Validate parameters
            if max_use <= 0:
                return False, _("Maximum uses must be a positive number.")
                
            if quota_data_mb <= 0:
                return False, _("Data quota must be a positive number of megabytes.")
                
            if quota_duration_min <= 0:
                return False, _("Time quota must be a positive number of minutes.")
                
            if max_devices <= 0:
                return False, _("Maximum devices must be a positive number.")
            
            # Set default expiration date if not provided
            if not expires_at:
                expires_at = timezone.now() + timezone.timedelta(days=30)
            elif expires_at <= timezone.now():
                return False, _("Expiration date must be in the future.")
            
            # Generate a unique voucher code
            code = cls.generate_voucher_code()
            
            # Create the voucher
            voucher = Voucher.objects.create(
                code=code,
                created_by=created_by,
                max_use=max_use,
                used_count=0,
                quota_data_mb=quota_data_mb,
                quota_duration_min=quota_duration_min,
                max_devices=max_devices,
                is_active=is_active,
                expires_at=expires_at,
                notes=notes
            )
            
            # Log the voucher creation
            AuditService.record_data_modification(
                user=created_by,
                action='voucher_creation',
                resource_type='voucher',
                resource_id=str(voucher.id),
                ip_address=ip_address,
                details={
                    "code": code,
                    "max_use": max_use,
                    "quota_data_mb": quota_data_mb,
                    "quota_duration_min": quota_duration_min,
                    "max_devices": max_devices,
                    "expires_at": expires_at.isoformat()
                }
            )
            
            return True, voucher
            
        except Exception as e:
            logger.error(f"Voucher creation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while creating the voucher. Please try again.")
    
    @classmethod
    @transaction.atomic
    def bulk_create_vouchers(cls, created_by: User, count: int, max_use: int, quota_data_mb: int,
                           quota_duration_min: int, max_devices: int = 1, expires_at: Optional[timezone.datetime] = None,
                           notes: str = "", is_active: bool = True, ip_address: Optional[str] = None) -> Tuple[bool, Union[List[Voucher], str]]:
        """
        Create multiple vouchers at once.
        
        Args:
            created_by: User creating the vouchers
            count: Number of vouchers to create
            max_use: Maximum number of times each voucher can be used
            quota_data_mb: Data quota in megabytes
            quota_duration_min: Time quota in minutes
            max_devices: Maximum number of devices that can use each voucher
            expires_at: Optional expiration date (defaults to 30 days from now)
            notes: Optional notes about the vouchers
            is_active: Whether the vouchers are active
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if voucher creation successful)
                - List of Voucher objects if successful, error message if failed
        """
        try:
            # Check permissions
            is_admin = created_by.is_superuser or (created_by.role and created_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can create vouchers.")
            
            # Validate parameters
            if count <= 0 or count > 100:
                return False, _("Count must be between 1 and 100.")
                
            if max_use <= 0:
                return False, _("Maximum uses must be a positive number.")
                
            if quota_data_mb <= 0:
                return False, _("Data quota must be a positive number of megabytes.")
                
            if quota_duration_min <= 0:
                return False, _("Time quota must be a positive number of minutes.")
                
            if max_devices <= 0:
                return False, _("Maximum devices must be a positive number.")
            
            # Set default expiration date if not provided
            if not expires_at:
                expires_at = timezone.now() + timezone.timedelta(days=30)
            elif expires_at <= timezone.now():
                return False, _("Expiration date must be in the future.")
            
            # Create vouchers
            vouchers = []
            for _ in range(count):
                # Generate a unique voucher code
                code = cls.generate_voucher_code()
                
                # Create the voucher
                voucher = Voucher.objects.create(
                    code=code,
                    created_by=created_by,
                    max_use=max_use,
                    used_count=0,
                    quota_data_mb=quota_data_mb,
                    quota_duration_min=quota_duration_min,
                    max_devices=max_devices,
                    is_active=is_active,
                    expires_at=expires_at,
                    notes=notes
                )
                
                vouchers.append(voucher)
            
            # Log the bulk voucher creation
            AuditService.record_data_modification(
                user=created_by,
                action='bulk_voucher_creation',
                resource_type='voucher',
                resource_id="bulk",
                ip_address=ip_address,
                details={
                    "count": count,
                    "max_use": max_use,
                    "quota_data_mb": quota_data_mb,
                    "quota_duration_min": quota_duration_min,
                    "max_devices": max_devices,
                    "expires_at": expires_at.isoformat()
                }
            )
            
            return True, vouchers
            
        except Exception as e:
            logger.error(f"Bulk voucher creation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while creating the vouchers. Please try again.")
    
    @classmethod
    def validate_voucher(cls, code: str, ip_address: Optional[str] = None) -> Tuple[bool, Union[Dict[str, Any], str]]:
        """
        Validate a voucher code without using it.
        
        Args:
            code: Voucher code to validate
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if voucher is valid)
                - Voucher information if valid, error message if invalid
        """
        try:
            # Normalize code
            code = code.strip().upper()
            
            # Check if voucher exists
            try:
                voucher = Voucher.objects.get(code=code)
            except Voucher.DoesNotExist:
                return False, _("Invalid voucher code.")
            
            # Check if voucher is valid
            if not voucher.is_active:
                return False, _("This voucher is inactive.")
                
            if voucher.expires_at < timezone.now():
                return False, _("This voucher has expired.")
                
            if voucher.used_count >= voucher.max_use:
                return False, _("This voucher has reached its maximum usage limit.")
            
            # Voucher is valid, return information
            voucher_info = {
                'id': voucher.id,
                'code': voucher.code,
                'quota_data_mb': voucher.quota_data_mb,
                'quota_duration_min': voucher.quota_duration_min,
                'max_devices': voucher.max_devices,
                'remaining_uses': voucher.max_use - voucher.used_count,
                'expires_at': voucher.expires_at
            }
            
            # Log the voucher validation
            AuditService.record_data_access(
                user=None,  # Anonymous at this stage
                action='voucher_validation',
                resource_type='voucher',
                resource_id=str(voucher.id),
                ip_address=ip_address,
                details={
                    "code": code,
                    "valid": True
                }
            )
            
            return True, voucher_info
            
        except Exception as e:
            logger.error(f"Voucher validation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while validating the voucher. Please try again.")
    
    @classmethod
    @transaction.atomic
    def use_voucher(cls, code: str, user: User, device: Device, 
                   ip_address: Optional[str] = None) -> Tuple[bool, Union[VoucherUsage, str]]:
        """
        Use a voucher code for a device.
        
        Args:
            code: Voucher code to use
            user: User using the voucher
            device: Device to use the voucher with
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if voucher usage successful)
                - VoucherUsage object if successful, error message if failed
        """
        try:
            # Normalize code
            code = code.strip().upper()
            
            # Check if voucher exists
            try:
                voucher = Voucher.objects.get(code=code)
            except Voucher.DoesNotExist:
                return False, _("Invalid voucher code.")
            
            # Check if voucher is valid
            if not voucher.is_active:
                return False, _("This voucher is inactive.")
                
            if voucher.expires_at < timezone.now():
                return False, _("This voucher has expired.")
                
            if voucher.used_count >= voucher.max_use:
                return False, _("This voucher has reached its maximum usage limit.")
            
            # Check if device belongs to user
            if device.user.id != user.id:
                return False, _("The device does not belong to this user.")
            
            # Check if device is blocked
            if device.status == Device.STATUS_BLOCKED:
                return False, _("This device is blocked and cannot use vouchers.")
            
            # Check if device has already used this voucher
            if VoucherUsage.objects.filter(voucher=voucher, device=device).exists():
                return False, _("This device has already used this voucher.")
            
            # Check if voucher has reached its device limit
            device_count = VoucherUsage.objects.filter(voucher=voucher).values('device').distinct().count()
            if device_count >= voucher.max_devices:
                return False, _("This voucher has reached its maximum device limit (%(max)d).") % {'max': voucher.max_devices}
            
            # Create voucher usage
            usage = VoucherUsage.objects.create(
                voucher=voucher,
                user=user,
                device=device,
                used_at=timezone.now(),
                data_used_bytes=0,
                time_used_seconds=0,
                is_active=True,
                ip_address=ip_address
            )
            
            # Increment voucher used count
            voucher.used_count += 1
            
            # If voucher has reached max use, deactivate it
            if voucher.used_count >= voucher.max_use:
                voucher.is_active = False
                
            voucher.save()
            
            # Log the voucher usage
            AuditService.record_data_modification(
                user=user,
                action='voucher_usage',
                resource_type='voucher',
                resource_id=str(voucher.id),
                ip_address=ip_address,
                details={
                    "code": code,
                    "device_id": device.id,
                    "device_mac": device.mac_address
                }
            )
            
            return True, usage
            
        except Exception as e:
            logger.error(f"Voucher usage error: {str(e)}", exc_info=True)
            return False, _("An error occurred while using the voucher. Please try again.")
    
    @classmethod
    @transaction.atomic
    def update_voucher_usage(cls, voucher_usage_id: int, data_used_bytes: Optional[int] = None,
                            time_used_seconds: Optional[int] = None) -> bool:
        """
        Update a voucher usage with consumption data.
        
        Args:
            voucher_usage_id: ID of the voucher usage to update
            data_used_bytes: Optional data used in bytes
            time_used_seconds: Optional time used in seconds
            
        Returns:
            True if update successful, False otherwise
        """
        try:
            # Check if voucher usage exists
            try:
                usage = VoucherUsage.objects.get(id=voucher_usage_id)
            except VoucherUsage.DoesNotExist:
                return False
            
            # Update data usage if provided
            if data_used_bytes is not None and data_used_bytes > 0:
                usage.data_used_bytes += data_used_bytes
            
            # Update time usage if provided
            if time_used_seconds is not None and time_used_seconds > 0:
                usage.time_used_seconds += time_used_seconds
            
            # Check if quota is exceeded
            data_quota_bytes = usage.voucher.quota_data_mb * 1024 * 1024
            time_quota_seconds = usage.voucher.quota_duration_min * 60
            
            # Deactivate if either quota is exceeded
            if usage.data_used_bytes >= data_quota_bytes or usage.time_used_seconds >= time_quota_seconds:
                usage.is_active = False
            
            usage.save()
            
            return True
            
        except Exception as e:
            logger.error(f"Voucher usage update error: {str(e)}", exc_info=True)
            return False
    
    @classmethod
    @transaction.atomic
    def deactivate_voucher(cls, voucher_id: int, deactivated_by: User,
                          ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Deactivate a voucher.
        
        Args:
            voucher_id: ID of the voucher to deactivate
            deactivated_by: User deactivating the voucher
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if deactivation successful)
                - Success/error message
        """
        try:
            # Check permissions
            is_admin = deactivated_by.is_superuser or (deactivated_by.role and deactivated_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can deactivate vouchers.")
            
            # Check if voucher exists
            try:
                voucher = Voucher.objects.get(id=voucher_id)
            except Voucher.DoesNotExist:
                return False, _("Voucher not found.")
            
            # Check if voucher is already inactive
            if not voucher.is_active:
                return False, _("Voucher is already inactive.")
            
            # Deactivate the voucher
            voucher.is_active = False
            voucher.save()
            
            # Log the voucher deactivation
            AuditService.record_data_modification(
                user=deactivated_by,
                action='voucher_deactivation',
                resource_type='voucher',
                resource_id=str(voucher.id),
                ip_address=ip_address,
                details={
                    "code": voucher.code
                }
            )
            
            return True, _("Voucher deactivated successfully.")
            
        except Exception as e:
            logger.error(f"Voucher deactivation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while deactivating the voucher. Please try again.")
    
    @classmethod
    @transaction.atomic
    def delete_voucher(cls, voucher_id: int, deleted_by: User,
                      ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Delete a voucher.
        
        Args:
            voucher_id: ID of the voucher to delete
            deleted_by: User deleting the voucher
            ip_address: Optional IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if deletion successful)
                - Success/error message
        """
        try:
            # Check permissions
            is_admin = deleted_by.is_superuser or (deleted_by.role and deleted_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can delete vouchers.")
            
            # Check if voucher exists
            try:
                voucher = Voucher.objects.get(id=voucher_id)
            except Voucher.DoesNotExist:
                return False, _("Voucher not found.")
            
            # Check if voucher has been used
            if voucher.used_count > 0:
                return False, _("Cannot delete a voucher that has been used. Deactivate it instead.")
            
            # Save voucher info for logging
            voucher_info = {
                "id": voucher.id,
                "code": voucher.code,
                "created_by": voucher.created_by.id
            }
            
            # Delete the voucher
            voucher.delete()
            
            # Log the voucher deletion
            AuditService.record_data_modification(
                user=deleted_by,
                action='voucher_deletion',
                resource_type='voucher',
                resource_id=str(voucher_info["id"]),
                ip_address=ip_address,
                details=voucher_info
            )
            
            return True, _("Voucher deleted successfully.")
            
        except Exception as e:
            logger.error(f"Voucher deletion error: {str(e)}", exc_info=True)
            return False, _("An error occurred while deleting the voucher. Please try again.")
    
    @classmethod
    def get_vouchers_by_creator(cls, creator_id: int) -> List[Voucher]:
        """
        Get all vouchers created by a user.
        
        Args:
            creator_id: ID of the user who created the vouchers
            
        Returns:
            List of vouchers created by the user
        """
        try:
            return Voucher.objects.filter(created_by_id=creator_id).order_by('-created_at')
        except Exception as e:
            logger.error(f"Error getting vouchers by creator: {str(e)}", exc_info=True)
            return []
    
    @classmethod
    def get_voucher_by_code(cls, code: str) -> Optional[Voucher]:
        """
        Get a voucher by its code.
        
        Args:
            code: Voucher code
            
        Returns:
            Voucher object if found, None otherwise
        """
        try:
            code = code.strip().upper()
            return Voucher.objects.filter(code=code).first()
        except Exception as e:
            logger.error(f"Error getting voucher by code: {str(e)}", exc_info=True)
            return None
    
    @classmethod
    def get_voucher_usages(cls, voucher_id: int) -> List[VoucherUsage]:
        """
        Get all usages of a voucher.
        
        Args:
            voucher_id: ID of the voucher
            
        Returns:
            List of voucher usages
        """
        try:
            return VoucherUsage.objects.filter(voucher_id=voucher_id).order_by('-used_at')
        except Exception as e:
            logger.error(f"Error getting voucher usages: {str(e)}", exc_info=True)
            return []
    
    @classmethod
    def check_device_voucher_status(cls, device_id: int) -> Dict[str, Any]:
        """
        Check the voucher status for a device.
        
        Args:
            device_id: ID of the device
            
        Returns:
            Dictionary containing voucher status information
        """
        try:
            # Get the device
            try:
                device = Device.objects.get(id=device_id)
            except Device.DoesNotExist:
                return {'error': _("Device not found.")}
            
            # Get active voucher usages for this device
            active_usage = VoucherUsage.objects.filter(
                device=device,
                is_active=True
            ).select_related('voucher').first()
            
            if not active_usage:
                return {
                    'has_active_voucher': False
                }
            
            # Get voucher details
            voucher = active_usage.voucher
            
            # Calculate usage percentages
            data_quota_bytes = voucher.quota_data_mb * 1024 * 1024
            time_quota_seconds = voucher.quota_duration_min * 60
            
            data_usage_percentage = min(100, (active_usage.data_used_bytes / data_quota_bytes) * 100) if data_quota_bytes > 0 else 0
            time_usage_percentage = min(100, (active_usage.time_used_seconds / time_quota_seconds) * 100) if time_quota_seconds > 0 else 0
            
            # Calculate remaining quotas
            data_remaining_mb = max(0, (data_quota_bytes - active_usage.data_used_bytes) / (1024 * 1024))
            time_remaining_min = max(0, (time_quota_seconds - active_usage.time_used_seconds) / 60)
            
            return {
                'has_active_voucher': True,
                'voucher_code': voucher.code,
                'data_quota_mb': voucher.quota_data_mb,
                'time_quota_min': voucher.quota_duration_min,
                'data_used_mb': active_usage.data_used_bytes / (1024 * 1024),
                'time_used_min': active_usage.time_used_seconds / 60,
                'data_remaining_mb': data_remaining_mb,
                'time_remaining_min': time_remaining_min,
                'data_usage_percentage': data_usage_percentage,
                'time_usage_percentage': time_usage_percentage,
                'used_at': active_usage.used_at
            }
            
        except Exception as e:
            logger.error(f"Error checking device voucher status: {str(e)}", exc_info=True)
            return {'error': _("An error occurred while checking device voucher status.")}
    
    @classmethod
    def generate_voucher_code(cls) -> str:
        """
        Generate a unique voucher code.
        
        Returns:
            Unique voucher code
        """
        while True:
            # Generate a random code
            code = ''.join(random.choice(cls.CHARS) for _ in range(cls.CODE_LENGTH))
            
            # Check if code already exists
            if not Voucher.objects.filter(code=code).exists():
                return code
