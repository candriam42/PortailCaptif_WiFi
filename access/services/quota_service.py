"""
Quota Service for Captive Portal.

This module provides services for quota management.

TODO:
- Implement data usage tracking
- Add time usage tracking
- Implement quota enforcement
- Add quota alert generation
"""

"""
Quota Service for Captive Portal.

This module provides services for quota management, including
checking, enforcing, and updating user quotas for data usage,
connection time, and device limits.
"""

import logging
from typing import Dict, Tuple, Optional, Union, List, Any

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from access.models import Device, VoucherUsage
from accounts.models import User
from billing.services.subscription_service import SubscriptionService
from audit.services.audit_service import AuditService
from notifications.services.email_notification_service import EmailNotificationService

logger = logging.getLogger('captive_portal')


class QuotaService:
    """
    Service for quota management.
    
    This service handles all quota-related functionality including
    checking, enforcing, and updating user quotas for data usage,
    connection time, and device limits. It ensures that users stay
    within their allocated resource limits.
    """
    
    # Quota alert thresholds
    ALERT_THRESHOLDS = [50, 75, 90, 95]
    
    @classmethod
    def check_user_quota(cls, user_id: int) -> Dict[str, Any]:
        """
        Check a user's current quota status.
        
        Args:
            user_id: ID of the user to check quota for
            
        Returns:
            Dictionary containing quota status information
        """
        try:
            # Get the user
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return {'error': _("User not found.")}
            
            # Get user's active subscription
            active_subscription = SubscriptionService.get_active_subscription(user.id)
            
            # If no active subscription, check if user is using vouchers
            if not active_subscription:
                # Check if user has guest role
                is_guest = user.role and user.role.name == 'guest'
                
                if not is_guest:
                    return {
                        'has_quota': False,
                        'quota_source': 'none',
                        'message': _("No active subscription or voucher.")
                    }
                
                # Check for active voucher usages
                active_voucher_usages = VoucherUsage.objects.filter(
                    user=user,
                    is_active=True
                ).select_related('voucher')
                
                if not active_voucher_usages:
                    return {
                        'has_quota': False,
                        'quota_source': 'none',
                        'message': _("No active voucher.")
                    }
                
                # Calculate aggregated voucher quota
                total_data_quota_mb = sum(usage.voucher.quota_data_mb for usage in active_voucher_usages)
                total_time_quota_min = sum(usage.voucher.quota_duration_min for usage in active_voucher_usages)
                total_device_limit = sum(usage.voucher.max_devices for usage in active_voucher_usages)
                
                # Calculate used quota
                total_data_used_mb = sum(usage.data_used_bytes for usage in active_voucher_usages) / (1024 * 1024)
                total_time_used_min = sum(usage.time_used_seconds for usage in active_voucher_usages) / 60
                current_device_count = Device.objects.filter(user=user).count()
                
                # Calculate percentages
                data_usage_percentage = min(100, (total_data_used_mb / total_data_quota_mb) * 100) if total_data_quota_mb > 0 else 0
                time_usage_percentage = min(100, (total_time_used_min / total_time_quota_min) * 100) if total_time_quota_min > 0 else 0
                device_usage_percentage = min(100, (current_device_count / total_device_limit) * 100) if total_device_limit > 0 else 0
                
                return {
                    'has_quota': True,
                    'quota_source': 'voucher',
                    'data_quota_mb': total_data_quota_mb,
                    'time_quota_min': total_time_quota_min,
                    'device_limit': total_device_limit,
                    'data_used_mb': total_data_used_mb,
                    'time_used_min': total_time_used_min,
                    'device_count': current_device_count,
                    'data_usage_percentage': data_usage_percentage,
                    'time_usage_percentage': time_usage_percentage,
                    'device_usage_percentage': device_usage_percentage,
                    'data_remaining_mb': max(0, total_data_quota_mb - total_data_used_mb),
                    'time_remaining_min': max(0, total_time_quota_min - total_time_used_min),
                    'devices_remaining': max(0, total_device_limit - current_device_count)
                }
            
            # If user has an active subscription
            plan = active_subscription.plan
            
            # Calculate used quota
            devices = Device.objects.filter(user=user)
            current_device_count = devices.count()
            total_data_used_bytes = sum(device.data_used_bytes for device in devices)
            total_data_used_mb = total_data_used_bytes / (1024 * 1024)
            
            # Calculate percentages
            data_quota_mb = plan.quota_data_mb
            device_limit = plan.max_devices
            
            data_usage_percentage = min(100, (total_data_used_mb / data_quota_mb) * 100) if data_quota_mb > 0 else 0
            device_usage_percentage = min(100, (current_device_count / device_limit) * 100) if device_limit > 0 else 0
            
            # Calculate time remaining in subscription
            subscription_days_remaining = active_subscription.days_remaining()
            subscription_percentage_used = active_subscription.get_usage_percentage()
            
            return {
                'has_quota': True,
                'quota_source': 'subscription',
                'subscription_id': active_subscription.id,
                'plan_name': plan.name,
                'data_quota_mb': data_quota_mb,
                'device_limit': device_limit,
                'data_used_mb': total_data_used_mb,
                'device_count': current_device_count,
                'data_usage_percentage': data_usage_percentage,
                'device_usage_percentage': device_usage_percentage,
                'data_remaining_mb': max(0, data_quota_mb - total_data_used_mb),
                'devices_remaining': max(0, device_limit - current_device_count),
                'subscription_days_remaining': subscription_days_remaining,
                'subscription_percentage_used': subscription_percentage_used
            }
            
        except Exception as e:
            logger.error(f"Error checking user quota: {str(e)}", exc_info=True)
            return {'error': _("An error occurred while checking quota.")}
    
    @classmethod
    def check_device_quota(cls, device_id: int) -> Dict[str, Any]:
        """
        Check a device's current quota status.
        
        Args:
            device_id: ID of the device to check quota for
            
        Returns:
            Dictionary containing quota status information
        """
        try:
            # Get the device
            try:
                device = Device.objects.get(id=device_id)
            except Device.DoesNotExist:
                return {'error': _("Device not found.")}
            
            user = device.user
            
            # Check if device is using a voucher
            active_voucher_usage = VoucherUsage.objects.filter(
                device=device,
                is_active=True
            ).select_related('voucher').first()
            
            if active_voucher_usage:
                # Get voucher details
                voucher = active_voucher_usage.voucher
                
                # Calculate usage percentages
                data_quota_bytes = voucher.quota_data_mb * 1024 * 1024
                time_quota_seconds = voucher.quota_duration_min * 60
                
                data_usage_percentage = min(100, (active_voucher_usage.data_used_bytes / data_quota_bytes) * 100) if data_quota_bytes > 0 else 0
                time_usage_percentage = min(100, (active_voucher_usage.time_used_seconds / time_quota_seconds) * 100) if time_quota_seconds > 0 else 0
                
                # Calculate remaining quotas
                data_remaining_mb = max(0, (data_quota_bytes - active_voucher_usage.data_used_bytes) / (1024 * 1024))
                time_remaining_min = max(0, (time_quota_seconds - active_voucher_usage.time_used_seconds) / 60)
                
                return {
                    'has_quota': True,
                    'quota_source': 'voucher',
                    'voucher_code': voucher.code,
                    'data_quota_mb': voucher.quota_data_mb,
                    'time_quota_min': voucher.quota_duration_min,
                    'data_used_mb': active_voucher_usage.data_used_bytes / (1024 * 1024),
                    'time_used_min': active_voucher_usage.time_used_seconds / 60,
                    'data_remaining_mb': data_remaining_mb,
                    'time_remaining_min': time_remaining_min,
                    'data_usage_percentage': data_usage_percentage,
                    'time_usage_percentage': time_usage_percentage
                }
            
            # Check if user has active subscription
            active_subscription = SubscriptionService.get_active_subscription(user.id)
            
            if not active_subscription:
                return {
                    'has_quota': False,
                    'quota_source': 'none',
                    'message': _("No active subscription or voucher for this device.")
                }
            
            # If user has an active subscription
            plan = active_subscription.plan
            
            # Calculate device's data usage
            data_used_mb = device.data_used_bytes / (1024 * 1024)
            
            # Calculate usage percentage
            data_quota_mb = plan.quota_data_mb
            data_usage_percentage = min(100, (data_used_mb / data_quota_mb) * 100) if data_quota_mb > 0 else 0
            
            return {
                'has_quota': True,
                'quota_source': 'subscription',
                'subscription_id': active_subscription.id,
                'plan_name': plan.name,
                'data_quota_mb': data_quota_mb,
                'data_used_mb': data_used_mb,
                'data_usage_percentage': data_usage_percentage,
                'data_remaining_mb': max(0, data_quota_mb - data_used_mb)
            }
            
        except Exception as e:
            logger.error(f"Error checking device quota: {str(e)}", exc_info=True)
            return {'error': _("An error occurred while checking device quota.")}
    
    @classmethod
    @transaction.atomic
    def update_device_data_usage(cls, device_id: int, bytes_used: int, 
                                ip_address: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Update a device's data usage and check if quota is exceeded.
        
        Args:
            device_id: ID of the device to update
            bytes_used: Number of bytes used
            ip_address: Optional IP address for logging
            
        Returns:
            Tuple containing:
                - Success flag (True if update successful)
                - Dictionary with quota status and actions to take
        """
        try:
            # Get the device
            try:
                device = Device.objects.get(id=device_id)
            except Device.DoesNotExist:
                return False, {'error': _("Device not found.")}
            
            user = device.user
            
            # Update device data usage
            previous_usage = device.data_used_bytes
            device.data_used_bytes += bytes_used
            device.last_activity = timezone.now()
            device.save(update_fields=['data_used_bytes', 'last_activity'])
            
            # Check if device is using a voucher
            active_voucher_usage = VoucherUsage.objects.filter(
                device=device,
                is_active=True
            ).select_related('voucher').first()
            
            if active_voucher_usage:
                # Update voucher usage
                active_voucher_usage.data_used_bytes += bytes_used
                
                # Check if quota exceeded
                data_quota_bytes = active_voucher_usage.voucher.quota_data_mb * 1024 * 1024
                quota_exceeded = active_voucher_usage.data_used_bytes >= data_quota_bytes
                
                # Calculate usage percentage
                usage_percentage = min(100, (active_voucher_usage.data_used_bytes / data_quota_bytes) * 100) if data_quota_bytes > 0 else 0
                
                # Check for threshold crossing
                for threshold in cls.ALERT_THRESHOLDS:
                    previous_percentage = (previous_usage / data_quota_bytes) * 100 if data_quota_bytes > 0 else 0
                    if previous_percentage < threshold <= usage_percentage:
                        # Threshold crossed, send alert
                        cls._send_quota_alert(
                            user=user,
                            device=device,
                            quota_type='data',
                            percentage=usage_percentage,
                            source='voucher',
                            voucher_code=active_voucher_usage.voucher.code
                        )
                
                # If quota exceeded, deactivate usage
                if quota_exceeded:
                    active_voucher_usage.is_active = False
                    
                    # Log quota exceeded
                    AuditService.record_data_modification(
                        user=user,
                        action='voucher_quota_exceeded',
                        resource_type='voucher_usage',
                        resource_id=str(active_voucher_usage.id),
                        ip_address=ip_address,
                        details={
                            "voucher_code": active_voucher_usage.voucher.code,
                            "quota_type": "data",
                            "device_id": device.id
                        }
                    )
                    
                    # Send quota exceeded notification
                    EmailNotificationService.send_quota_exceeded_notification(
                        user=user,
                        quota_type='data',
                        source='voucher',
                        voucher_code=active_voucher_usage.voucher.code
                    )
                
                active_voucher_usage.save()
                
                return True, {
                    'quota_source': 'voucher',
                    'quota_exceeded': quota_exceeded,
                    'usage_percentage': usage_percentage,
                    'action': 'disconnect' if quota_exceeded else 'none'
                }
            
            # Check if user has active subscription
            active_subscription = SubscriptionService.get_active_subscription(user.id)
            
            if not active_subscription:
                # User has no quota source, disconnect
                return True, {
                    'quota_source': 'none',
                    'quota_exceeded': True,
                    'action': 'disconnect'
                }
            
            # User has subscription, check quota
            plan = active_subscription.plan
            data_quota_bytes = plan.quota_data_mb * 1024 * 1024
            
            # Calculate total data usage across all user's devices
            all_devices = Device.objects.filter(user=user)
            total_data_used = sum(d.data_used_bytes for d in all_devices)
            
            # Check if quota exceeded
            quota_exceeded = total_data_used >= data_quota_bytes
            
            # Calculate usage percentage
            usage_percentage = min(100, (total_data_used / data_quota_bytes) * 100) if data_quota_bytes > 0 else 0
            
            # Check for threshold crossing
            previous_total = total_data_used - bytes_used
            for threshold in cls.ALERT_THRESHOLDS:
                previous_percentage = (previous_total / data_quota_bytes) * 100 if data_quota_bytes > 0 else 0
                if previous_percentage < threshold <= usage_percentage:
                    # Threshold crossed, send alert
                    cls._send_quota_alert(
                        user=user,
                        device=device,
                        quota_type='data',
                        percentage=usage_percentage,
                        source='subscription',
                        plan_name=plan.name
                    )
            
            # If quota exceeded, log and notify
            if quota_exceeded:
                # Log quota exceeded
                AuditService.record_data_modification(
                    user=user,
                    action='subscription_quota_exceeded',
                    resource_type='subscription',
                    resource_id=str(active_subscription.id),
                    ip_address=ip_address,
                    details={
                        "plan_
