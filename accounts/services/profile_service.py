"""
Profile Service for Captive Portal.

This module provides services for user profile management, including
profile updates, settings management, and profile data retrieval.
"""

import logging
from typing import Dict, Tuple, Optional, Union, Any

from django.db import transaction
from django.utils.translation import gettext_lazy as _

from accounts.models import User
from accounts.services.validation_service import ValidationService
from accounts.services.auth_service import AuthService
from audit.services.audit_service import AuditService

logger = logging.getLogger('captive_portal')


class ProfileService:
    """
    Service for user profile management.
    
    This service handles all profile-related functionality including
    profile updates, settings management, and profile data retrieval.
    It ensures that profile data is validated and stored correctly.
    """
    
    @classmethod
    def get_user_profile(cls, user_id: int, requesting_user: User) -> Tuple[bool, Union[User, str]]:
        """
        Get a user's profile information.
        
        Args:
            user_id: ID of the user to get profile for
            requesting_user: User making the request
            
        Returns:
            Tuple containing:
                - Success flag (True if profile retrieval successful)
                - User object if successful, error message if failed
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Check permissions
            if user.id != requesting_user.id:
                # Only admins can view other users' profiles
                AuthService.require_permission(requesting_user, ['admin', 'superadmin'])
            
            # Log the profile access
            AuditService.record_data_access(
                user=requesting_user,
                action='profile_view',
                resource_type='user',
                resource_id=str(user.id)
            )
            
            return True, user
            
        except Exception as e:
            logger.error(f"Profile retrieval error: {str(e)}", exc_info=True)
            return False, _("An error occurred while retrieving the profile. Please try again.")
    
    @classmethod
    @transaction.atomic
    def update_user_profile(cls, user_id: int, profile_data: Dict[str, Any], 
                           requesting_user: User, ip_address: Optional[str] = None) -> Tuple[bool, Union[User, str]]:
        """
        Update a user's profile information.
        
        Args:
            user_id: ID of the user to update profile for
            profile_data: Dictionary containing profile update data
            requesting_user: User making the request
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if profile update successful)
                - User object if successful, error message if failed
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Check permissions
            if user.id != requesting_user.id:
                # Only admins can update other users' profiles
                AuthService.require_permission(requesting_user, ['admin', 'superadmin'])
            
            # Extract and validate fields
            validation_errors = {}
            
            # First name
            if 'first_name' in profile_data:
                first_name = profile_data.get('first_name', '').strip()
                if not first_name:
                    validation_errors['first_name'] = _("First name is required.")
            
            # Last name
            if 'last_name' in profile_data:
                last_name = profile_data.get('last_name', '').strip()
                if not last_name:
                    validation_errors['last_name'] = _("Last name is required.")
            
            # Email - validate only if changing
            if 'email' in profile_data and profile_data['email'] != user.email:
                email = profile_data.get('email', '').lower().strip()
                email_valid, email_error = ValidationService.validate_email(email)
                if not email_valid:
                    validation_errors['email'] = email_error
                
                # If changing email, check if admin or require current password
                if user.id == requesting_user.id and not requesting_user.is_staff:
                    current_password = profile_data.get('current_password')
                    if not current_password:
                        validation_errors['current_password'] = _("Current password is required to change email.")
                    elif not user.check_password(current_password):
                        validation_errors['current_password'] = _("Current password is incorrect.")
            
            # Phone
            if 'phone' in profile_data:
                phone = profile_data.get('phone', '')
                if phone:
                    phone_valid, phone_error = ValidationService.validate_phone(phone)
                    if not phone_valid:
                        validation_errors['phone'] = phone_error
            
            # Role - only admins can change roles
            if 'role' in profile_data:
                from accounts.models import Role
                
                role_name = profile_data.get('role')
                if role_name:
                    # Only superadmins can assign admin roles
                    if role_name in ['admin', 'superadmin'] and not requesting_user.is_superuser:
                        validation_errors['role'] = _("You don't have permission to assign admin roles.")
                    
                    # Check if role exists
                    try:
                        role = Role.objects.get(name=role_name)
                    except Role.DoesNotExist:
                        validation_errors['role'] = _("Role does not exist.")
            
            # If there are validation errors, return them
            if validation_errors:
                return False, validation_errors
            
            # Update fields
            if 'first_name' in profile_data:
                user.first_name = profile_data['first_name'].strip()
            
            if 'last_name' in profile_data:
                user.last_name = profile_data['last_name'].strip()
            
            if 'email' in profile_data and profile_data['email'] != user.email:
                user.email = profile_data['email'].lower().strip()
                # If user changes own email, require verification
                if user.id == requesting_user.id:
                    user.is_validated = False
                
                # Reset verification data to trigger new verification
                user.verification_data = {}
            
            if 'phone' in profile_data:
                user.phone = profile_data['phone']
            
            # Role - only admins can change roles
            if 'role' in profile_data and requesting_user.is_staff:
                from accounts.models import Role
                
                role_name = profile_data.get('role')
                if role_name:
                    role = Role.objects.get(name=role_name)
                    user.role = role
            
            # Save the updated user
            user.save()
            
            # Log the profile update
            AuditService.record_data_modification(
                user=requesting_user,
                action='profile_update',
                resource_type='user',
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"updated_fields": list(profile_data.keys())}
            )
            
            # If email was changed, send verification email
            if 'email' in profile_data and profile_data['email'] != user.email and user.id == requesting_user.id:
                from accounts.services.registration_service import RegistrationService
                
                verification_token = RegistrationService.generate_verification_token(user)
                
                # Send verification email
                from django.conf import settings
                from notifications.services.email_notification_service import EmailNotificationService
                
                verification_url = f"{settings.FRONTEND_URL}/verify-email/{user.id}/{verification_token}"
                
                EmailNotificationService.send_verification_email(
                    user=user,
                    verification_url=verification_url
                )
            
            return True, user
            
        except Exception as e:
            logger.error(f"Profile update error: {str(e)}", exc_info=True)
            return False, _("An error occurred while updating the profile. Please try again.")
    
    @classmethod
    @transaction.atomic
    def change_password(cls, user_id: int, password_data: Dict[str, str], 
                       requesting_user: User, ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Change a user's password.
        
        Args:
            user_id: ID of the user to change password for
            password_data: Dictionary containing password change data
            requesting_user: User making the request
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if password change successful)
                - Success/error message
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Check permissions
            is_admin_reset = False
            if user.id != requesting_user.id:
                # Only admins can change other users' passwords
                AuthService.require_permission(requesting_user, ['admin', 'superadmin'])
                is_admin_reset = True
            
            # Extract fields
            current_password = password_data.get('current_password')
            new_password = password_data.get('new_password')
            confirm_password = password_data.get('confirm_password')
            
            # Validate fields
            if not new_password:
                return False, _("New password is required.")
            
            if new_password != confirm_password:
                return False, _("New password and confirmation do not match.")
            
            # Validate new password
            password_valid, password_error = ValidationService.validate_password(new_password, user)
            if not password_valid:
                return False, password_error
            
            # If not admin reset, require current password
            if not is_admin_reset:
                if not current_password:
                    return False, _("Current password is required.")
                
                if not user.check_password(current_password):
                    AuditService.record_data_modification(
                        user=requesting_user,
                        action='password_change',
                        resource_type='user',
                        resource_id=str(user.id),
                        ip_address=ip_address,
                        details={"success": False, "reason": "incorrect_current_password"}
                    )
                    return False, _("Current password is incorrect.")
            
            # Change the password
            user.set_password(new_password)
            user.save(update_fields=['password'])
            
            # Log the password change
            AuditService.record_data_modification(
                user=requesting_user,
                action='password_change',
                resource_type='user',
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"success": True, "admin_reset": is_admin_reset}
            )
            
            # Notify user if it was an admin reset
            if is_admin_reset:
                from notifications.services.email_notification_service import EmailNotificationService
                
                EmailNotificationService.send_password_reset_notification(
                    user=user,
                    admin_email=requesting_user.email
                )
            
            return True, _("Password changed successfully.")
            
        except Exception as e:
            logger.error(f"Password change error: {str(e)}", exc_info=True)
            return False, _("An error occurred while changing the password. Please try again.")
    
    @classmethod
    @transaction.atomic
    def delete_account(cls, user_id: int, delete_data: Dict[str, str], 
                      requesting_user: User, ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Delete a user account.
        
        Args:
            user_id: ID of the user to delete
            delete_data: Dictionary containing deletion data (password confirmation)
            requesting_user: User making the request
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if deletion successful)
                - Success/error message
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Check permissions
            is_admin_deletion = False
            if user.id != requesting_user.id:
                # Only admins can delete other users' accounts
                AuthService.require_permission(requesting_user, ['admin', 'superadmin'])
                is_admin_deletion = True
                
                # Superadmins can only be deleted by other superadmins
                if user.is_superuser and not requesting_user.is_superuser:
                    return False, _("You don't have permission to delete a superadmin account.")
            
            # If self-deletion, require password confirmation
            if not is_admin_deletion:
                password = delete_data.get('password')
                
                if not password:
                    return False, _("Password confirmation is required to delete your account.")
                
                if not user.check_password(password):
                    AuditService.record_data_modification(
                        user=requesting_user,
                        action='account_deletion',
                        resource_type='user',
                        resource_id=str(user.id),
                        ip_address=ip_address,
                        details={"success": False, "reason": "incorrect_password"}
                    )
                    return False, _("Password is incorrect.")
            
            # Log the account deletion
            AuditService.record_data_modification(
                user=requesting_user,
                action='account_deletion',
                resource_type='user',
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"success": True, "admin_deletion": is_admin_deletion}
            )
            
            # Save email for notification
            user_email = user.email
            
            # Delete the user
            user.delete()
            
            # If admin deletion, notify the user
            if is_admin_deletion:
                from notifications.services.email_notification_service import EmailNotificationService
                
                EmailNotificationService.send_account_deleted_notification(
                    email=user_email,
                    admin_email=requesting_user.email
                )
            
            return True, _("Account deleted successfully.")
            
        except Exception as e:
            logger.error(f"Account deletion error: {str(e)}", exc_info=True)
            return False, _("An error occurred while deleting the account. Please try again.")
    
    @classmethod
    def get_user_subscription_data(cls, user: User) -> Dict[str, Any]:
        """
        Get subscription data for a user.
        
        Args:
            user: User to get subscription data for
            
        Returns:
            Dictionary containing subscription data
        """
        # Get the user's active subscription
        active_subscription = user.subscriptions.filter(is_active=True, status='active').first()
        
        if not active_subscription:
            return {
                'has_subscription': False,
                'subscription': None
            }
        
        # Calculate remaining time and data quota
        remaining_days = active_subscription.days_remaining()
        
        # Get plan details
        plan = active_subscription.plan
        
        return {
            'has_subscription': True,
            'subscription': {
                'id': active_subscription.id,
                'plan_name': plan.name,
                'status': active_subscription.status,
                'start_date': active_subscription.start_date,
                'end_date': active_subscription.end_date,
                'remaining_days': remaining_days,
                'auto_renew': active_subscription.auto_renew,
                'max_devices': plan.max_devices,
                'data_quota_mb': plan.quota_data_mb
            }
        }
    
    @classmethod
    def get_user_devices_data(cls, user: User) -> Dict[str, Any]:
        """
        Get device data for a user.
        
        Args:
            user: User to get device data for
            
        Returns:
            Dictionary containing device data
        """
        devices = user.devices.all()
        
        # Count online devices
        online_devices_count = sum(1 for device in devices if device.is_online())
        
        return {
            'device_count': devices.count(),
            'online_devices': online_devices_count
        }
    
    @classmethod
    def get_user_statistics(cls, user: User) -> Dict[str, Any]:
        """
        Get usage statistics for a user.
        
        Args:
            user: User to get statistics for
            
        Returns:
            Dictionary containing usage statistics
        """
        from django.db.models import Sum
        
        # Get total data usage across all devices
        devices = user.devices.all()
        total_data_bytes = devices.aggregate(Sum('data_used_bytes'))['data_used_bytes__sum'] or 0
        total_data_mb = total_data_bytes / (1024 * 1024)
        
        # Get subscription info
        subscription_data = cls.get_user_subscription_data(user)
        
        # Get quota usage percentage if user has a subscription
        quota_percentage = 0
        if subscription_data['has_subscription']:
            quota_mb = subscription_data['subscription']['data_quota_mb']
            if quota_mb > 0:
                quota_percentage = min(100, (total_data_mb / quota_mb) * 100)
        
        return {
            'total_data_usage_mb': round(total_data_mb, 2),
            'quota_percentage': round(quota_percentage, 2),
            'login_count': user.logs.filter(action='login', module='accounts').count(),
            'subscription_active': subscription_data['has_subscription']
        }
