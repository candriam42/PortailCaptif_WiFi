"""
Registration Service for Captive Portal.

This module provides services for user registration.

TODO:
- Implement user registration logic
- Add email verification
- Implement validation of user data
- Add account activation
"""

"""
Registration Service for Captive Portal.

This module provides services for user registration, account activation,
and email verification. It handles new user creation, verification token
generation, and account activation processes.
"""

import logging
import secrets
from typing import Dict, Tuple, Optional, Any, Union

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from accounts.models import User, Role
from audit.services.audit_service import AuditService
from notifications.services.email_notification_service import EmailNotificationService

logger = logging.getLogger('captive_portal')


class RegistrationService:
    """
    Service for user registration and account activation.
    
    This service handles new user registration, email verification,
    and account activation processes. It manages the creation of new users
    and ensures proper role assignment and verification procedures.
    """
    
    # Constants for verification token
    VERIFICATION_TOKEN_LENGTH = 64
    VERIFICATION_TOKEN_EXPIRY_HOURS = 48
    
    @classmethod
    @transaction.atomic
    def register_user(cls, user_data: Dict[str, Any], ip_address: Optional[str] = None,
                     user_agent: Optional[str] = None) -> Tuple[bool, Union[User, str]]:
        """
        Register a new user.
        
        Args:
            user_data: Dictionary containing user registration data
            ip_address: IP address of the request (for audit logging)
            user_agent: User agent of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if registration successful)
                - User object if successful, error message if failed
        """
        try:
            # Extract required fields
            email = user_data.get('email', '').lower().strip()
            password = user_data.get('password', '')
            first_name = user_data.get('first_name', '').strip()
            last_name = user_data.get('last_name', '').strip()
            
            # Validate required fields
            if not email:
                return False, _("Email is required.")
            if not password:
                return False, _("Password is required.")
            if not first_name:
                return False, _("First name is required.")
            if not last_name:
                return False, _("Last name is required.")
            
            # Check if user already exists
            if User.objects.filter(email=email).exists():
                return False, _("A user with this email already exists.")
            
            # Determine the role - default to subscriber for self-registration
            role = None
            if 'role' in user_data and user_data['role']:
                try:
                    role = Role.objects.get(name=user_data['role'])
                except Role.DoesNotExist:
                    logger.warning(f"Attempted to register with non-existent role: {user_data['role']}")
                    role = None
            
            # If no specific role provided, get the default subscriber role
            if not role:
                try:
                    role = Role.objects.get(name='subscriber')
                except Role.DoesNotExist:
                    # Create the role if it doesn't exist
                    Role.create_default_roles()
                    role = Role.objects.get(name='subscriber')
            
            # Create the user
            user = User.objects.create_user(
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password,
                is_active=True,  # User is active but not validated
                is_validated=False,  # Email verification required
                role=role
            )
            
            # Add any additional fields
            for key, value in user_data.items():
                if key not in ['email', 'password', 'first_name', 'last_name', 'role'] and hasattr(user, key):
                    setattr(user, key, value)
            
            user.save()
            
            # Generate verification token
            verification_token = cls.generate_verification_token(user)
            
            # Log the registration
            AuditService.record_data_modification(
                user=user,
                action='user_registration',
                resource_type='user',
                resource_id=str(user.id),
                ip_address=ip_address,
                user_agent=user_agent,
                details={"role": role.name if role else None}
            )
            
            # Send verification email
            verification_url = f"{settings.FRONTEND_URL}/verify-email/{user.id}/{verification_token}"
            
            # Use notification service to send welcome email with verification link
            EmailNotificationService.send_verification_email(
                user=user,
                verification_url=verification_url
            )
            
            return True, user
            
        except Exception as e:
            logger.error(f"Registration error: {str(e)}", exc_info=True)
            return False, _("An error occurred during registration. Please try again.")
    
    @classmethod
    def generate_verification_token(cls, user: User) -> str:
        """
        Generate a verification token for a user.
        
        Args:
            user: User object to generate token for
            
        Returns:
            Verification token
        """
        # Generate a secure random token
        token = secrets.token_urlsafe(cls.VERIFICATION_TOKEN_LENGTH)
        
        # Store the token in the user's data
        if not hasattr(user, 'verification_data') or not user.verification_data:
            user.verification_data = {}
        
        user.verification_data = {
            'token': token,
            'expires_at': (timezone.now() + timezone.timedelta(hours=cls.VERIFICATION_TOKEN_EXPIRY_HOURS)).isoformat()
        }
        
        user.save(update_fields=['verification_data'])
        
        return token
    
    @classmethod
    def verify_email(cls, user_id: int, token: str, ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Verify a user's email using a verification token.
        
        Args:
            user_id: ID of the user to verify
            token: Verification token
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if verification successful)
                - Success/error message
        """
        try:
            # Get the user
            user = User.objects.get(id=user_id)
            
            # Check if user is already verified
            if user.is_validated:
                return True, _("Your email has already been verified.")
            
            # Check if verification data exists
            if not hasattr(user, 'verification_data') or not user.verification_data:
                return False, _("Verification link is invalid or has expired. Please request a new one.")
            
            # Get verification data
            verification_data = user.verification_data
            
            # Check if token matches
            if verification_data.get('token') != token:
                AuditService.record_authentication(
                    user=user,
                    action='email_verification',
                    success=False,
                    ip_address=ip_address,
                    details={"reason": "invalid_token"}
                )
                return False, _("Verification link is invalid or has expired. Please request a new one.")
            
            # Check if token has expired
            try:
                expires_at = timezone.datetime.fromisoformat(verification_data.get('expires_at'))
                if timezone.now() > expires_at:
                    AuditService.record_authentication(
                        user=user,
                        action='email_verification',
                        success=False,
                        ip_address=ip_address,
                        details={"reason": "expired_token"}
                    )
                    return False, _("Verification link has expired. Please request a new one.")
            except (ValueError, TypeError):
                return False, _("Verification link is invalid. Please request a new one.")
            
            # Mark the user as validated
            user.is_validated = True
            
            # Clear verification data
            user.verification_data = {}
            
            user.save(update_fields=['is_validated', 'verification_data'])
            
            # Log the verification
            AuditService.record_authentication(
                user=user,
                action='email_verification',
                success=True,
                ip_address=ip_address
            )
            
            # Send welcome email
            EmailNotificationService.send_welcome_email(user)
            
            return True, _("Your email has been verified successfully. You can now log in.")
            
        except User.DoesNotExist:
            return False, _("User not found.")
        except Exception as e:
            logger.error(f"Email verification error: {str(e)}", exc_info=True)
            return False, _("An error occurred during email verification. Please try again.")
    
    @classmethod
    def resend_verification_email(cls, email: str) -> Tuple[bool, str]:
        """
        Resend a verification email to a user.
        
        Args:
            email: Email address of the user
            
        Returns:
            Tuple containing:
                - Success flag (True if email was sent)
                - Success/error message
        """
        try:
            # Get the user
            user = User.objects.get(email=email.lower().strip())
            
            # Check if user is already verified
            if user.is_validated:
                return True, _("Your email has already been verified. You can log in.")
            
            # Generate a new verification token
            verification_token = cls.generate_verification_token(user)
            
            # Generate verification URL
            verification_url = f"{settings.FRONTEND_URL}/verify-email/{user.id}/{verification_token}"
            
            # Send verification email
            EmailNotificationService.send_verification_email(
                user=user,
                verification_url=verification_url
            )
            
            return True, _("A new verification email has been sent to your email address.")
            
        except User.DoesNotExist:
            # Don't reveal that the user doesn't exist
            return True, _("If your email exists in our system, a verification email will be sent.")
        except Exception as e:
            logger.error(f"Resend verification email error: {str(e)}", exc_info=True)
            return False, _("An error occurred while sending the verification email. Please try again.")
    
    @classmethod
    @transaction.atomic
    def create_user_by_admin(cls, user_data: Dict[str, Any], admin_user: User,
                            ip_address: Optional[str] = None) -> Tuple[bool, Union[User, str]]:
        """
        Create a new user by an administrator.
        
        Args:
            user_data: Dictionary containing user data
            admin_user: Administrator creating the user
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if creation successful)
                - User object if successful, error message if failed
        """
        try:
            # Extract required fields
            email = user_data.get('email', '').lower().strip()
            first_name = user_data.get('first_name', '').strip()
            last_name = user_data.get('last_name', '').strip()
            
            # Validate required fields
            if not email:
                return False, _("Email is required.")
            if not first_name:
                return False, _("First name is required.")
            if not last_name:
                return False, _("Last name is required.")
            
            # Check if user already exists
            if User.objects.filter(email=email).exists():
                return False, _("A user with this email already exists.")
            
            # Determine the role
            role = None
            if 'role' in user_data and user_data['role']:
                try:
                    role = Role.objects.get(name=user_data['role'])
                except Role.DoesNotExist:
                    logger.warning(f"Attempted to create user with non-existent role: {user_data['role']}")
                    return False, _("The specified role does not exist.")
            
            # Check if admin has permission to assign this role
            if role and role.name in ['admin', 'superadmin'] and not admin_user.is_superuser:
                return False, _("You don't have permission to assign admin roles.")
            
            # Generate a random password if not provided
            password = user_data.get('password')
            if not password:
                password = User.objects.make_random_password(length=12)
                generate_password = True
            else:
                generate_password = False
            
            # Create the user
            user = User.objects.create_user(
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password,
                is_active=user_data.get('is_active', True),
                is_validated=user_data.get('is_validated', True),  # Admin-created users are pre-validated
                role=role
            )
            
            # Add any additional fields
            for key, value in user_data.items():
                if key not in ['email', 'password', 'first_name', 'last_name', 'role', 'is_active', 'is_validated'] and hasattr(user, key):
                    setattr(user, key, value)
            
            user.save()
            
            # Log the user creation
            AuditService.record_data_modification(
                user=admin_user,
                action='user_creation',
                resource_type='user',
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"role": role.name if role else None}
            )
            
            # Send welcome email with credentials if password was generated
            if generate_password:
                EmailNotificationService.send_account_created_email(
                    user=user,
                    password=password,
                    admin_email=admin_user.email
                )
            else:
                EmailNotificationService.send_welcome_email(user)
            
            return True, user
            
        except Exception as e:
            logger.error(f"Admin user creation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while creating the user. Please try again.")
