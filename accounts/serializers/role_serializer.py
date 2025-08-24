"""
Role Serializer for Captive Portal.

This module defines serializers for the Role model.

TODO:
- Implement RoleSerializer for full model
- Add RoleCreateSerializer for role creation
- Implement RoleUpdateSerializer for role updates
- Add field validation
"""

"""
Role Serializer for Captive Portal.

This module defines serializers for the Role model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from accounts.models import Role


class RoleSerializer(serializers.ModelSerializer):
    """
    Serializer for Role model.
    
    This serializer is used for role management operations.
    
    Permissions:
    - Read: Admin users can read all roles
    - Write: Only superadmins can create/update/delete roles
    """
    
    name_display = serializers.SerializerMethodField()
    
    def get_name_display(self, obj):
        """Get the display name of the role."""
        return obj.get_name_display()
    
    class Meta:
        model = Role
        fields = ['id', 'name', 'name_display', 'description']
        read_only_fields = ['id']
    
    def validate_name(self, value):
        """
        Validate that the role name is one of the predefined choices.
        
        Args:
            value: Role name to validate
            
        Returns:
            str: Validated role name
            
        Raises:
            serializers.ValidationError: If role name is invalid
        """
        valid_names = dict(Role.ROLE_CHOICES).keys()
        if value not in valid_names:
            valid_names_str = ', '.join(valid_names)
            raise serializers.ValidationError(
                _("Invalid role name. Must be one of: %(valid_names)s") % {'valid_names': valid_names_str}
            )
        return value
    
    def validate(self, data):
        """
        Validate the complete role data.
        
        Args:
            data: Role data to validate
            
        Returns:
            dict: Validated role data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Check if this is an update and the name is being changed for a system role
        if self.instance and 'name' in data and self.instance.name != data['name']:
            # Check if requesting user has permission to change role names
            request = self.context.get('request')
            if request and hasattr(request, 'user') and not request.user.is_superuser:
                raise serializers.ValidationError({
                    'name': _("Only superadmins can change role names.")
                })
        
        return data


class RoleListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for listing roles.
    
    This serializer is used for displaying role lists in admin interfaces
    and dropdown menus.
    
    Permissions:
    - Read: Admin users can list roles
    """
    
    name_display = serializers.SerializerMethodField()
    
    def get_name_display(self, obj):
        """Get the display name of the role."""
        return obj.get_name_display()
    
    class Meta:
        model = Role
        fields = ['id', 'name', 'name_display']
        read_only_fields = fields


class RoleDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for role information.
    
    This serializer is used for displaying detailed role information
    including associated users count.
    
    Permissions:
    - Read: Admin users can view role details
    """
    
    name_display = serializers.SerializerMethodField()
    users_count = serializers.SerializerMethodField()
    
    def get_name_display(self, obj):
        """Get the display name of the role."""
        return obj.get_name_display()
    
    def get_users_count(self, obj):
        """Get the number of users with this role."""
        return obj.users.count()
    
    class Meta:
        model = Role
        fields = ['id', 'name', 'name_display', 'description', 'users_count']
        read_only_fields = fields
