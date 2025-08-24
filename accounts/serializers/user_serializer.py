"""
User Serializer for Captive Portal.

This module defines serializers for the User model.

TODO:
- Implement UserSerializer for full model
- Add UserCreateSerializer for registration
- Implement UserUpdateSerializer for profile updates
- Add UserListSerializer for admin listing
- Implement field validation (email, phone, etc.)
"""

"""
User Serializer for Captive Portal.

This module defines serializers for the User model, handling CRUD operations
with appropriate validations and permission controls.
"""

import re
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from accounts.models import User, Role


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model with full details.
    
    This serializer is used for user profile operations and admin user management.
    
    Permissions:
    - Read: User can read their own profile, admins can read any profile
    - Write: User can update their own profile, admins can update any profile
    - Create: Only admins can create users
    - Delete: Only admins can delete users
    """
    
    password = serializers.CharField(
        write_only=True,
        required=False,
        style={'input_type': 'password'},
        help_text=_('Required for creating/updating password. Not returned in responses.')
    )
    
    role_name = serializers.SerializerMethodField()
    
    def get_role_name(self, obj):
        """Get the display name of the user's role."""
        return obj.role.get_name_display() if obj.role else None
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'phone', 
            'is_active', 'is_validated', 'role', 'role_name',
            'password', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_staff', 'is_superuser']
        extra_kwargs = {
            'email': {'required': True},
            'first_name': {'required': True},
            'last_name': {'required': True},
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
        # Check if email is being updated and is different
        if self.instance and self.instance.email == value:
            return value
            
        # Check if email is already in use
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(_("This email address is already in use."))
            
        # Additional email validation (domain check, format, etc.)
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, value):
            raise serializers.ValidationError(_("Enter a valid email address."))
            
        return value
    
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
        if not value:
            return None
            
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
    
    def validate_role(self, value):
        """
        Validate that the role assignment is allowed.
        
        Args:
            value: Role to validate
            
        Returns:
            Role: Validated role
            
        Raises:
            serializers.ValidationError: If role assignment is not allowed
        """
        if not value:
            return None
            
        # Get the requesting user from the context
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            return value
            
        user = request.user
        
        # Only admins and superadmins can assign roles
        if not user.is_superuser and (not user.role or not user.role.is_admin_role()):
            raise serializers.ValidationError(_("You don't have permission to assign roles."))
            
        # Only superadmins can assign admin or superadmin roles
        if value.is_admin_role() and not user.is_superuser:
            raise serializers.ValidationError(_("Only superadmins can assign admin roles."))
            
        return value
    
    def create(self, validated_data):
        """
        Create a new user with validated data.
        
        Args:
            validated_data: Validated data for user creation
            
        Returns:
            User: Created user object
        """
        password = validated_data.pop('password', None)
        user = User.objects.create_user(**validated_data)
        
        if password:
            user.set_password(password)
            user.save()
            
        return user
    
    def update(self, instance, validated_data):
        """
        Update an existing user with validated data.
        
        Args:
            instance: User instance to update
            validated_data: Validated data for user update
            
        Returns:
            User: Updated user object
        """
        password = validated_data.pop('password', None)
        
        # Update all other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
            
        # Handle password update separately
        if password:
            instance.set_password(password)
            
        instance.save()
        return instance


class UserCreateSerializer(UserSerializer):
    """
    Serializer for creating users with required password.
    
    This serializer is used for user registration and admin user creation.
    
    Permissions:
    - Create: Any user can register, admins can create any user
    """
    
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text=_('Required. Password for the new user.')
    )
    
    def validate(self, data):
        """
        Validate the complete user creation data.
        
        Args:
            data: Data to validate
            
        Returns:
            dict: Validated data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Ensure password is provided for user creation
        if 'password' not in data:
            raise serializers.ValidationError({'password': _("Password is required for user creation.")})
            
        return data


class UserUpdateSerializer(UserSerializer):
    """
    Serializer for updating users with optional password.
    
    This serializer is used for user profile updates and admin user management.
    
    Permissions:
    - Update: User can update their own profile, admins can update any profile
    """
    
    password = serializers.CharField(
        write_only=True,
        required=False,
        style={'input_type': 'password'},
        help_text=_('Optional. Only include if updating the password.')
    )
    
    current_password = serializers.CharField(
        write_only=True,
        required=False,
        style={'input_type': 'password'},
        help_text=_('Required if updating password. Current password for verification.')
    )
    
    def validate(self, data):
        """
        Validate the complete user update data.
        
        Args:
            data: Data to validate
            
        Returns:
            dict: Validated data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # If password is being updated, require current password (except for admins)
        if 'password' in data and data['password']:
            request = self.context.get('request')
            user = request.user if request and hasattr(request, 'user') else None
            
            # Skip current password check for admins updating other users
            is_admin_update = (user and user.id != self.instance.id and 
                              (user.is_superuser or (user.role and user.role.is_admin_role())))
            
            if not is_admin_update:
                current_password = data.get('current_password')
                if not current_password:
                    raise serializers.ValidationError({
                        'current_password': _("Current password is required to update password.")
                    })
                
                if not self.instance.check_password(current_password):
                    raise serializers.ValidationError({
                        'current_password': _("Current password is incorrect.")
                    })
            
        # Remove current_password from validated data as it's not a model field
        if 'current_password' in data:
            data.pop('current_password')
            
        return data


class UserListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for listing users.
    
    This serializer is used for displaying user lists in admin interfaces.
    
    Permissions:
    - Read: Only admins can list users
    """
    
    role_name = serializers.SerializerMethodField()
    
    def get_role_name(self, obj):
        """Get the display name of the user's role."""
        return obj.role.get_name_display() if obj.role else None
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 
            'is_active', 'is_validated', 'role', 'role_name', 
            'created_at'
        ]
        read_only_fields = fields


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for user profile view.
    
    This serializer is used for users to view their own profile details.
    
    Permissions:
    - Read: User can read their own profile
    """
    
    role_name = serializers.SerializerMethodField()
    subscription_active = serializers.SerializerMethodField()
    
    def get_role_name(self, obj):
        """Get the display name of the user's role."""
        return obj.role.get_name_display() if obj.role else None
    
    def get_subscription_active(self, obj):
        """Check if the user has an active subscription."""
        active_subscription = obj.subscriptions.filter(is_active=True, status='active').first()
        return bool(active_subscription)
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'phone',
            'is_active', 'is_validated', 'role_name', 
            'subscription_active', 'created_at'
        ]
        read_only_fields = fields
