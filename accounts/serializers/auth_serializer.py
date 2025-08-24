"""
Authentication Serializers for Captive Portal.

This module defines serializers for authentication operations.

TODO:
- Implement LoginSerializer for user login
- Add RegisterSerializer for user registration
- Implement TokenRefreshSerializer for JWT refresh
- Add TokenVerifySerializer for JWT verification
- Implement PasswordResetSerializer for password reset
"""

"""
Authentication Serializers for Captive Portal.

This module defines serializers for authentication operations such as
login, registration, token refresh, and password reset.
"""

import re
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from accounts.models import User


class LoginSerializer(serializers.Serializer):
    """
    Serializer for user login.
    
    This serializer is used to validate login credentials and return authentication tokens.
    
    Permissions:
    - Create: Any user can attempt login
    """
    
    email = serializers.EmailField(
        required=True,
        help_text=_('Email address used for login')
    )
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
        help_text=_('Password for authentication')
    )
    remember_me = serializers.BooleanField(
        required=False,
        default=False,
        help_text=_('Whether to extend token lifetime')
    )
    
    def validate_email(self, value):
        """
        Validate email format.
        
        Args:
            value: Email to validate
            
        Returns:
            str: Validated email
            
        Raises:
            serializers.ValidationError: If email format is invalid
        """
        # Basic email validation
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, value):
            raise serializers.ValidationError(_("Enter a valid email address."))
            
        return value.lower()  # Normalize to lowercase
    
    def validate(self, data):
        """
        Validate the complete login data.
        
        Note: Actual authentication is handled in the view or service layer.
        This just does basic validation of the request data format.
        
        Args:
            data: Login data to validate
            
        Returns:
            dict: Validated login data
        """
        return data


class TokenRefreshSerializer(serializers.Serializer):
    """
    Serializer for refreshing JWT tokens.
    
    This serializer is used to validate refresh tokens and issue new access tokens.
    
    Permissions:
    - Create: Any authenticated user can refresh their token
    """
    
    refresh = serializers.CharField(
        required=True,
        help_text=_('JWT refresh token')
    )
    
    def validate_refresh(self, value):
        """
        Validate the refresh token format.
        
        The actual validation of the token's signature and expiration
        is handled in the view or service layer.
        
        Args:
            value: Refresh token to validate
            
        Returns:
            str: Validated refresh token
            
        Raises:
            serializers.ValidationError: If token format is invalid
        """
        if not value or len(value) < 10:  # Basic check for token format
            raise serializers.ValidationError(_("Invalid refresh token format."))
            
        return value


class TokenVerifySerializer(serializers.Serializer):
    """
    Serializer for verifying JWT tokens.
    
    This serializer is used to check if a token is valid.
    
    Permissions:
    - Create: Any user can verify a token
    """
    
    token = serializers.CharField(
        required=True,
        help_text=_('JWT token to verify')
    )
    
    def validate_token(self, value):
        """
        Validate the token format.
        
        The actual validation of the token's signature and expiration
        is handled in the view or service layer.
        
        Args:
            value: Token to validate
            
        Returns:
            str: Validated token
            
        Raises:
            serializers.ValidationError: If token format is invalid
        """
        if not value or len(value) < 10:  # Basic check for token format
            raise serializers.ValidationError(_("Invalid token format."))
            
        return value


class RegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.
    
    This serializer is used for self-registration of new users.
    
    Permissions:
    - Create: Any unauthenticated user can register
    """
    
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text=_('Password for the new account')
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text=_('Confirm password')
    )
    
    terms_accepted = serializers.BooleanField(
        required=True,
        write_only=True,
        help_text=_('Indicates that the user has accepted the terms and conditions')
    )
    
    class Meta:
        model = User
        fields = [
            'email', 'first_name', 'last_name', 'phone',
            'password', 'password_confirm', 'terms_accepted'
        ]
        extra_kwargs = {
            'email': {'required': True},
            'first_name': {'required': True},
            'last_name': {'required': True},
            'phone': {'required': False},
        }
    
    def validate_email(self, value):
        """
        Validate email format and uniqueness.
        
        Args:
            value: Email to validate
            
        Returns:
            str: Validated email
            
        Raises:
            serializers.ValidationError: If email is invalid or already in use
        """
        # Check if email is already in use
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(_("This email address is already in use."))
            
        # Additional email validation (domain check, format, etc.)
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, value):
            raise serializers.ValidationError(_("Enter a valid email address."))
            
        return value.lower()  # Normalize to lowercase
    
    def validate_phone(self, value):
        """
        Validate phone number format.
        
        Args:
            value: Phone number to validate
            
        Returns:
            str: Validated phone number or None
            
        Raises:
            serializers.ValidationError: If phone number format is invalid
        """
        if not value:
            return None
            
        # Simple phone validation - can be enhanced with more sophisticated libraries
        phone_regex = r'^\+?1?\d{9,15}$'
        if not re.match(phone_regex, value):
            raise serializers.ValidationError(
                _("Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed.")
            )
            
        return value
    
    def validate_password(self, value):
        """
        Validate password strength.
        
        Args:
            value: Password to validate
            
        Returns:
            str: Validated password
            
        Raises:
            serializers.ValidationError: If password does not meet requirements
        """
        # Check password length
        if len(value) < 10:
            raise serializers.ValidationError(_("Password must be at least 10 characters long."))
            
        # Check for uppercase letter
        if not any(char.isupper() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one uppercase letter."))
            
        # Check for lowercase letter
        if not any(char.islower() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one lowercase letter."))
            
        # Check for digit
        if not any(char.isdigit() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one digit."))
            
        # Check for special character
        if not any(not char.isalnum() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one special character."))
            
        # Django's built-in password validation
        try:
            validate_password(value)
        except ValidationError as e:
            raise serializers.ValidationError(list(e.messages))
            
        return value
    
    def validate_terms_accepted(self, value):
        """
        Validate that terms and conditions are accepted.
        
        Args:
            value: Boolean indicating terms acceptance
            
        Returns:
            bool: Validated terms acceptance
            
        Raises:
            serializers.ValidationError: If terms are not accepted
        """
        if not value:
            raise serializers.ValidationError(_("You must accept the terms and conditions to register."))
            
        return value
    
    def validate(self, data):
        """
        Validate the complete registration data.
        
        Args:
            data: Registration data to validate
            
        Returns:
            dict: Validated registration data
            
        Raises:
            serializers.ValidationError: If passwords don't match or terms not accepted
        """
        # Check that passwords match
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': _("Passwords don't match.")
            })
            
        # Remove password_confirm and terms_accepted from the validated data
        # as they are not model fields
        data.pop('password_confirm')
        data.pop('terms_accepted')
            
        return data
    
    def create(self, validated_data):
        """
        Create a new user with validated data.
        
        Args:
            validated_data: Validated data for user creation
            
        Returns:
            User: Created user object
        """
        # Set default values for new users
        validated_data['is_active'] = True
        validated_data['is_validated'] = False  # Requires email verification
        
        # Create user with create_user method to properly hash password
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        
        # TODO: Assign default subscriber role
        
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    """
    Serializer for password reset request.
    
    This serializer is used to request a password reset link.
    
    Permissions:
    - Create: Any user can request a password reset
    """
    
    email = serializers.EmailField(
        required=True,
        help_text=_('Email address for the account to reset password')
    )
    
    def validate_email(self, value):
        """
        Validate email format.
        
        Note: We don't confirm whether the email exists or not in the response
        to prevent user enumeration attacks.
        
        Args:
            value: Email to validate
            
        Returns:
            str: Validated email
            
        Raises:
            serializers.ValidationError: If email format is invalid
        """
        # Basic email validation
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, value):
            raise serializers.ValidationError(_("Enter a valid email address."))
            
        return value.lower()  # Normalize to lowercase


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Serializer for confirming password reset.
    
    This serializer is used to set a new password using a reset token.
    
    Permissions:
    - Create: Any user with a valid reset token can reset their password
    """
    
    token = serializers.CharField(
        required=True,
        help_text=_('Password reset token')
    )
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
        help_text=_('New password')
    )
    password_confirm = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
        help_text=_('Confirm new password')
    )
    
    def validate_token(self, value):
        """
        Validate the token format.
        
        The actual validation of the token is handled in the view or service layer.
        
        Args:
            value: Token to validate
            
        Returns:
            str: Validated token
            
        Raises:
            serializers.ValidationError: If token format is invalid
        """
        if not value or len(value) < 10:  # Basic check for token format
            raise serializers.ValidationError(_("Invalid token format."))
            
        return value
    
    def validate_password(self, value):
        """
        Validate password strength.
        
        Args:
            value: Password to validate
            
        Returns:
            str: Validated password
            
        Raises:
            serializers.ValidationError: If password does not meet requirements
        """
        # Check password length
        if len(value) < 10:
            raise serializers.ValidationError(_("Password must be at least 10 characters long."))
            
        # Check for uppercase letter
        if not any(char.isupper() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one uppercase letter."))
            
        # Check for lowercase letter
        if not any(char.islower() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one lowercase letter."))
            
        # Check for digit
        if not any(char.isdigit() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one digit."))
            
        # Check for special character
        if not any(not char.isalnum() for char in value):
            raise serializers.ValidationError(_("Password must contain at least one special character."))
            
        # Django's built-in password validation
        try:
            validate_password(value)
        except ValidationError as e:
            raise serializers.ValidationError(list(e.messages))
            
        return value
    
    def validate(self, data):
        """
        Validate the complete password reset data.
        
        Args:
            data: Password reset data to validate
            
        Returns:
            dict: Validated password reset data
            
        Raises:
            serializers.ValidationError: If passwords don't match
        """
        # Check that passwords match
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': _("Passwords don't match.")
            })
            
        # Remove password_confirm from the validated data as it's not needed
        data.pop('password_confirm')
            
        return data
