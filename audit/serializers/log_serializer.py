"""
Log Serializer for Captive Portal.

This module defines serializers for the Log model.

TODO:
- Implement LogSerializer for full model
- Add LogFilterSerializer for filtering logs
- Implement field validation
"""

"""
Log Serializer for Captive Portal.

This module defines serializers for the Log model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from audit.models import Log
from accounts.serializers.user_serializer import UserListSerializer


class LogSerializer(serializers.ModelSerializer):
    """
    Serializer for Log model.
    
    This serializer is used for log management operations.
    
    Permissions:
    - Read: Admin users can read logs
    - Write: System operations only, logs are immutable once created
    """
    
    actor_details = UserListSerializer(source='actor', read_only=True)
    
    class Meta:
        model = Log
        fields = [
            'id', 'actor', 'actor_details', 'level', 'module',
            'action', 'details', 'ip_address', 'user_agent',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate_level(self, value):
        """
        Validate log level.
        
        Args:
            value: Log level to validate
            
        Returns:
            str: Validated log level
            
        Raises:
            serializers.ValidationError: If log level is invalid
        """
        valid_levels = dict(Log.LEVEL_CHOICES).keys()
        if value not in valid_levels:
            valid_levels_str = ', '.join(valid_levels)
            raise serializers.ValidationError(
                _("Invalid log level. Must be one of: %(valid_levels)s") % {'valid_levels': valid_levels_str}
            )
        return value
    
    def validate_module(self, value):
        """
        Validate log module.
        
        Args:
            value: Log module to validate
            
        Returns:
            str: Validated log module
            
        Raises:
            serializers.ValidationError: If log module is invalid
        """
        valid_modules = dict(Log.MODULE_CHOICES).keys()
        if value not in valid_modules:
            valid_modules_str = ', '.join(valid_modules)
            raise serializers.ValidationError(
                _("Invalid log module. Must be one of: %(valid_modules)s") % {'valid_modules': valid_modules_str}
            )
        return value
    
    def validate_action(self, value):
        """
        Validate log action.
        
        Args:
            value: Log action to validate
            
        Returns:
            str: Validated log action
            
        Raises:
            serializers.ValidationError: If log action is invalid
        """
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError(_("Log action cannot be empty."))
        return value
    
    def validate_details(self, value):
        """
        Validate log details.
        
        Args:
            value: Log details to validate
            
        Returns:
            dict: Validated log details
            
        Raises:
            serializers.ValidationError: If log details are invalid
        """
        # Ensure details is a dictionary if provided
        if value is not None and not isinstance(value, dict):
            raise serializers.ValidationError(_("Log details must be a JSON object."))
        return value


class LogListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing logs.
    
    This serializer is used for displaying log lists in admin interfaces.
    
    Permissions:
    - Read: Admin users can list logs
    """
    
    actor_email = serializers.SerializerMethodField()
    level_display = serializers.SerializerMethodField()
    module_display = serializers.SerializerMethodField()
    
    def get_actor_email(self, obj):
        """Get the email of the actor if available."""
        return obj.actor.email if obj.actor else None
    
    def get_level_display(self, obj):
        """Get the display name of the log level."""
        return obj.get_level_display()
    
    def get_module_display(self, obj):
        """Get the display name of the log module."""
        return obj.get_module_display()
    
    class Meta:
        model = Log
        fields = [
            'id', 'actor_email', 'level', 'level_display',
            'module', 'module_display', 'action', 'ip_address',
            'created_at'
        ]
        read_only_fields = fields


class LogDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed log information.
    
    This serializer is used for displaying detailed log information.
    
    Permissions:
    - Read: Admin users can view log details
    """
    
    actor_details = UserListSerializer(source='actor', read_only=True)
    level_display = serializers.SerializerMethodField()
    module_display = serializers.SerializerMethodField()
    
    def get_level_display(self, obj):
        """Get the display name of the log level."""
        return obj.get_level_display()
    
    def get_module_display(self, obj):
        """Get the display name of the log module."""
        return obj.get_module_display()
    
    class Meta:
        model = Log
        fields = [
            'id', 'actor', 'actor_details', 'level', 'level_display',
            'module', 'module_display', 'action', 'details',
            'ip_address', 'user_agent', 'created_at'
        ]
        read_only_fields = fields


class LogCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating logs.
    
    This serializer is used when creating new log entries.
    
    Permissions:
    - Create: System operations only, not directly creatable by users
    """
    
    class Meta:
        model = Log
        fields = [
            'actor', 'level', 'module', 'action',
            'details', 'ip_address', 'user_agent'
        ]
        extra_kwargs = {
            'level': {'default': Log.LEVEL_INFO},
            'module': {'default': Log.MODULE_SYSTEM},
        }
    
    def validate_level(self, value):
        """
        Validate log level.
        
        Args:
            value: Log level to validate
            
        Returns:
            str: Validated log level
            
        Raises:
            serializers.ValidationError: If log level is invalid
        """
        valid_levels = dict(Log.LEVEL_CHOICES).keys()
        if value not in valid_levels:
            valid_levels_str = ', '.join(valid_levels)
            raise serializers.ValidationError(
                _("Invalid log level. Must be one of: %(valid_levels)s") % {'valid_levels': valid_levels_str}
            )
        return value
    
    def validate_module(self, value):
        """
        Validate log module.
        
        Args:
            value: Log module to validate
            
        Returns:
            str: Validated log module
            
        Raises:
            serializers.ValidationError: If log module is invalid
        """
        valid_modules = dict(Log.MODULE_CHOICES).keys()
        if value not in valid_modules:
            valid_modules_str = ', '.join(valid_modules)
            raise serializers.ValidationError(
                _("Invalid log module. Must be one of: %(valid_modules)s") % {'valid_modules': valid_modules_str}
            )
        return value
    
    def validate_action(self, value):
        """
        Validate log action.
        
        Args:
            value: Log action to validate
            
        Returns:
            str: Validated log action
            
        Raises:
            serializers.ValidationError: If log action is invalid
        """
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError(_("Log action cannot be empty."))
        return value
