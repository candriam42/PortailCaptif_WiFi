"""
Authentication Service for Captive Portal.

This module provides services for user authentication.

TODO:
- Implement user authentication logic
- Add JWT token generation and validation
- Implement token refresh and blacklisting
- Add rate limiting for login attempts
"""

"""
Authentication Service for Captive Portal.

This module provides services for user authentication, token management,
and authorization functions. It handles login, logout, token refresh,
token verification, and password management.
"""

import logging
import datetime
from typing import Dict, Tuple, Optional, Union, Any

from django.conf import settings
from django.contrib.auth import authenticate
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import exceptions
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from accounts.models import User
from audit.services.audit_service import AuditService

logger = logging.getLogger('captive_portal')


class AuthService:
    """
    Service for user authentication and token management.
    
    This service handles all authentication-related functionality
    including login, token refresh, token verification, logout, and
    user permissions checking.
    """
    
    TOKEN_LIFETIME_NORMAL = getattr(settings, 'SIMPLE_JWT', {}).get('ACCESS_TOKEN_LIFETIME', datetime.timedelta(minutes=5))
    TOKEN_LIFETIME_REMEMBER = datetime.timedelta(days=7)  # Extended token lifetime for "remember me" option
    
    @classmethod
    def authenticate_user(cls, email: str, password: str, ip_address: Optional[str] = None, 
                         user_agent: Optional[str] = None) -> Tuple[bool, Optional[User], str]:
        """
        Authenticate a user with email and password.
        
        Args:
            email: User's email address
            password: User's password
            ip_address: IP address of the request (for audit logging)
            user_agent: User agent of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if authentication successful)
                - User object or None
                - Error message if authentication failed
        """
        if not email or not password:
            return False, None, _("Email and password are required.")
        
        try:
            # Convert email to lowercase for case-insensitive matching
            email = email.lower().strip()
            
            # Authenticate the user
            user = authenticate(username=email, password=password)
            
            if not user:
                # Record failed login attempt
                try:
                    attempted_user = User.objects.get(email=email)
                    AuditService.record_authentication(
                        user=attempted_user,
                        action='login',
                        success=False,
                        ip_address=ip_address,
                        user_agent=user_agent,
                        details={"reason": "invalid_credentials"}
                    )
                except User.DoesNotExist:
                    # Don't log if user doesn't exist to avoid leaking user existence
                    pass
                    
                return False, None, _("Invalid email or password.")
            
            # Check if the user is active
            if not user.is_active:
                AuditService.record_authentication(
                    user=user,
                    action='login',
                    success=False,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    details={"reason": "inactive_account"}
                )
                return False, None, _("This account has been deactivated.")
            
            # Record successful login
            AuditService.record_authentication(
                user=user,
                action='login',
                success=True,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            return True, user, ""
            
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}", exc_info=True)
            return False, None, _("An error occurred during authentication. Please try again.")
    
    @classmethod
    def generate_tokens(cls, user: User, remember_me: bool = False) -> Dict[str, str]:
        """
        Generate JWT tokens for a user.
        
        Args:
            user: User object to generate tokens for
            remember_me: Whether to extend token lifetime
            
        Returns:
            Dictionary containing access and refresh tokens
            
        Raises:
            ValueError: If user is inactive
        """
        if not user.is_active:
            raise ValueError(_("Cannot generate tokens for inactive user"))
        
        # Generate refresh token
        refresh = RefreshToken.for_user(user)
        
        # If remember_me is True, extend token lifetime
        if remember_me:
            refresh.set_exp(lifetime=cls.TOKEN_LIFETIME_REMEMBER)
        
        # Extract user roles and permissions for token payload
        user_data = {
            "user_id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_active": user.is_active,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
        }
        
        if user.role:
            user_data["role"] = user.role.name
        
        # Add user data to token payload
        for key, value in user_data.items():
            refresh[key] = value
        
        # Generate tokens
        tokens = {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'access_expiration': (timezone.now() + cls.TOKEN_LIFETIME_REMEMBER if remember_me 
                                 else timezone.now() + cls.TOKEN_LIFETIME_NORMAL).isoformat(),
            'user': user_data
        }
        
        return tokens
    
    @classmethod
    def refresh_token(cls, refresh_token: str) -> Dict[str, str]:
        """
        Refresh an access token using a refresh token.
        
        Args:
            refresh_token: Refresh token string
            
        Returns:
            Dictionary containing new access token
            
        Raises:
            TokenError: If refresh token is invalid
            exceptions.AuthenticationFailed: If token is blacklisted or user is inactive
        """
        try:
            refresh = RefreshToken(refresh_token)
            
            # Get user from token
            user_id = refresh.get('user_id')
            
            try:
                user = User.objects.get(id=user_id)
                
                # Check if user is still active
                if not user.is_active:
                    AuditService.record_authentication(
                        user=user,
                        action='token_refresh',
                        success=False,
                        details={"reason": "inactive_account"}
                    )
                    raise exceptions.AuthenticationFailed(_("User is inactive"))
                
                # Create new access token
                access_token = refresh.access_token
                
                # Add user data to access token
                access_token['user_id'] = user.id
                access_token['email'] = user.email
                access_token['first_name'] = user.first_name
                access_token['last_name'] = user.last_name
                access_token['is_active'] = user.is_active
                access_token['is_staff'] = user.is_staff
                access_token['is_superuser'] = user.is_superuser
                
                if user.role:
                    access_token['role'] = user.role.name
                
                # Calculate token expiration
                expiration = timezone.now() + cls.TOKEN_LIFETIME_NORMAL
                
                # Record token refresh
                AuditService.record_authentication(
                    user=user,
                    action='token_refresh',
                    success=True
                )
                
                return {
                    'access': str(access_token),
                    'access_expiration': expiration.isoformat()
                }
                
            except User.DoesNotExist:
                logger.warning(f"Token refresh attempted for non-existent user ID: {user_id}")
                raise exceptions.AuthenticationFailed(_("User not found"))
            
        except TokenError as e:
            logger.warning(f"Token refresh failed: {str(e)}")
            raise exceptions.AuthenticationFailed(_("Invalid refresh token"))
    
    @classmethod
    def verify_token(cls, token: str) -> bool:
        """
        Verify a JWT token.
        
        Args:
            token: Token string to verify
            
        Returns:
            True if token is valid, False otherwise
        """
        try:
            # Try to decode the token - this will validate the signature and expiration
            from rest_framework_simplejwt.tokens import AccessToken
            AccessToken(token)
            return True
        except Exception as e:
            logger.debug(f"Token verification failed: {str(e)}")
            return False
    
    @classmethod
    def logout(cls, refresh_token: str, user: User, ip_address: Optional[str] = None, 
              user_agent: Optional[str] = None) -> bool:
        """
        Logout a user by blacklisting their refresh token.
        
        Args:
            refresh_token: Refresh token to blacklist
            user: User logging out
            ip_address: IP address of the request (for audit logging)
            user_agent: User agent of the request (for audit logging)
            
        Returns:
            True if logout was successful, False otherwise
        """
        try:
            # Blacklist the refresh token
            from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
            
            # Parse the token
            refresh = RefreshToken(refresh_token)
            
            # Add to blacklist
            # First find or create the outstanding token
            token_obj, _ = OutstandingToken.objects.get_or_create(
                token=refresh_token,
                defaults={
                    'user_id': user.id,
                    'jti': refresh['jti'],
                    'expires_at': timezone.datetime.fromtimestamp(refresh['exp'], timezone.utc)
                }
            )
            
            # Then blacklist it
            BlacklistedToken.objects.get_or_create(token=token_obj)
            
            # Record logout
            AuditService.record_authentication(
                user=user,
                action='logout',
                success=True,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Logout error: {str(e)}", exc_info=True)
            return False
    
    @classmethod
    def check_permission(cls, user: User, required_role: Union[str, list], 
                         resource_owner_id: Optional[int] = None) -> bool:
        """
        Check if a user has the required permissions.
        
        Args:
            user: User to check permissions for
            required_role: Required role or list of roles
            resource_owner_id: ID of the resource owner, if applicable
                              (used to check if user owns the resource)
            
        Returns:
            True if user has permission, False otherwise
        """
        # Superusers have all permissions
        if user.is_superuser:
            return True
        
        # Allow access to own resources
        if resource_owner_id is not None and user.id == resource_owner_id:
            return True
        
        # If user has no role, they have no permissions
        if not user.role:
            return False
        
        # Convert single role to list for consistent processing
        if isinstance(required_role, str):
            required_role = [required_role]
        
        # Check if user's role is in the list of required roles
        return user.role.name in required_role
    
    @classmethod
    def require_permission(cls, user: User, required_role: Union[str, list], 
                          resource_owner_id: Optional[int] = None) -> None:
        """
        Require that a user has the specified permission, raising an exception if not.
        
        Args:
            user: User to check permissions for
            required_role: Required role or list of roles
            resource_owner_id: ID of the resource owner, if applicable
            
        Raises:
            exceptions.PermissionDenied: If user doesn't have the required permission
        """
        if not cls.check_permission(user, required_role, resource_owner_id):
            AuditService.record_authorization(
                user=user,
                action='permission_check',
                resource_type='system',
                resource_id='permission',
                success=False,
                details={"required_role": required_role}
            )
            raise exceptions.PermissionDenied(_("You do not have permission to perform this action."))
    
    @classmethod
    def reset_password(cls, user: User, new_password: str, current_password: Optional[str] = None, 
                      is_admin_reset: bool = False, ip_address: Optional[str] = None) -> bool:
        """
        Reset a user's password.
        
        Args:
            user: User whose password is being reset
            new_password: New password
            current_password: Current password (required for non-admin resets)
            is_admin_reset: Whether this is an admin-initiated reset
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            True if password was reset successfully, False otherwise
            
        Raises:
            ValueError: If current password is incorrect or missing
        """
        # If not an admin reset, verify current password
        if not is_admin_reset and current_password:
            if not user.check_password(current_password):
                AuditService.record_data_modification(
                    user=user,
                    action='password_reset',
                    resource_type='user',
                    resource_id=str(user.id),
                    ip_address=ip_address,
                    details={"success": False, "reason": "incorrect_current_password"}
                )
                raise ValueError(_("Current password is incorrect."))
        elif not is_admin_reset:
            # If not admin reset and no current password provided
            AuditService.record_data_modification(
                user=user,
                action='password_reset',
                resource_type='user',
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"success": False, "reason": "missing_current_password"}
            )
            raise ValueError(_("Current password is required."))
        
        # Set the new password
        user.set_password(new_password)
        user.save(update_fields=['password'])
        
        # Log the password reset
        AuditService.record_data_modification(
            user=user,
            action='password_reset',
            resource_type='user',
            resource_id=str(user.id),
            ip_address=ip_address,
            details={"success": True, "admin_reset": is_admin_reset}
        )
        
        return True
    
    @classmethod
    def initiate_password_reset(cls, email: str) -> Optional[str]:
        """
        Initiate a password reset process.
        
        Args:
            email: Email address of the user
            
        Returns:
            Reset token if user exists and is active, None otherwise
        """
        try:
            user = User.objects.get(email=email.lower().strip())
            
            # Check if user is active
            if not user.is_active:
                logger.info(f"Password reset attempted for inactive user: {email}")
                return None
            
            # Generate a password reset token
            from django.contrib.auth.tokens import PasswordResetTokenGenerator
            token_generator = PasswordResetTokenGenerator()
            token = token_generator.make_token(user)
            
            # Log the password reset initiation
            AuditService.record_data_modification(
                user=user,
                action='password_reset_initiate',
                resource_type='user',
                resource_id=str(user.id),
                details={"success": True}
            )
            
            return token
            
        except User.DoesNotExist:
            # Don't log anything to avoid leaking user existence
            return None
    
    @classmethod
    def validate_password_reset_token(cls, user_id: int, token: str) -> bool:
        """
        Validate a password reset token.
        
        Args:
            user_id: ID of the user
            token: Password reset token
            
        Returns:
            True if token is valid, False otherwise
        """
        try:
            user = User.objects.get(id=user_id)
            
            from django.contrib.auth.tokens import PasswordResetTokenGenerator
            token_generator = PasswordResetTokenGenerator()
            
            return token_generator.check_token(user, token)
            
        except User.DoesNotExist:
            return False
