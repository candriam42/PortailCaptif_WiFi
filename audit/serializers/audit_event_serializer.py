"""
Audit Event Serializer for Captive Portal.

This module defines serializers for the AuditEvent model.

TODO:
- Implement AuditEventSerializer for full model
- Add AuditEventFilterSerializer for filtering events
- Implement field validation
"""

"""
Audit Event Serializer for Captive Portal.

This module defines serializers for the AuditEvent model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from audit.models import AuditEvent
from accounts.serializers.user_serializer import UserListSerializer


class AuditEventSerializer(serializers.ModelSerializer):
    """
    Serializer for AuditEvent model.
    
    This serializer is used for audit event management operations.
    
    Permissions:
    - Read: Admin users can read audit events
    - Write: System operations only, audit events are immutable once created
    """
    
    user_details = UserListSerializer(source='user', read_only=True)
    event_type_display = serializers.SerializerMethodField()
    severity_display = serializers.SerializerMethodField()
    resource_type_display = serializers.SerializerMethodField()
    
    def get_event_type_display(self, obj):
        """Get the display name of the event type."""
        return obj.get_event_type_display()
    
    def get_severity_display(self, obj):
        """Get the display name of the severity level."""
        return obj.get_severity_display()
    
    def get_resource_type_display(self, obj):
        """Get the display name of the resource type."""
        return obj.get_resource_type_display()
    
    class Meta:
        model = AuditEvent
        fields = [
            'id', 'event_type', 'event_type_display', 'severity', 
            'severity_display', 'user', 'user_details', 'resource_type',
            'resource_type_display', 'resource_id', 'action', 'details',
            'ip_address', 'user_agent', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate_event_type(self, value):
        """
        Validate event type.
        
        Args:
            value: Event type to validate
            
        Returns:
            str: Validated event type
            
        Raises:
            serializers.ValidationError: If event type is invalid
        """
        valid_types = dict(AuditEvent.EVENT_TYPE_CHOICES).keys()
        if value not in valid_types:
            valid_types_str = ', '.join(valid_types)
            raise serializers.ValidationError(
                _("Invalid event type. Must be one of: %(valid_types)s") % {'valid_types': valid_types_str}
            )
        return value
    
    def validate_severity(self, value):
        """
        Validate severity level.
        
        Args:
            value: Severity level to validate
            
        Returns:
            str: Validated severity level
            
        Raises:
            serializers.ValidationError: If severity level is invalid
        """
        valid_severities = dict(AuditEvent.SEVERITY_CHOICES).keys()
        if value not in valid_severities:
            valid_severities_str = ', '.join(valid_severities)
            raise serializers.ValidationError(
                _("Invalid severity level. Must be one of: %(valid_severities)s") % {'valid_severities': valid_severities_str}
            )
        return value
    
    def validate_resource_type(self, value):
        """
        Validate resource type.
        
        Args:
            value: Resource type to validate
            
        Returns:
            str: Validated resource type
            
        Raises:
            serializers.ValidationError: If resource type is invalid
        """
        valid_resource_types = dict(AuditEvent.RESOURCE_TYPE_CHOICES).keys()
        if value not in valid_resource_types:
            valid_resource_types_str = ', '.join(valid_resource_types)
            raise serializers.ValidationError(
                _("Invalid resource type. Must be one of: %(valid_resource_types)s") % {'valid_resource_types': valid_resource_types_str}
            )
        return value
    
    def validate_action(self, value):
        """
        Validate audit event action.
        
        Args:
            value: Action to validate
            
        Returns:
            str: Validated action
            
        Raises:
            serializers.ValidationError: If action is invalid
        """
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError(_("Audit event action cannot be empty."))
        return value
    
    def validate_details(self, value):
        """
        Validate audit event details.
        
        Args:
            value: Details to validate
            
        Returns:
            dict: Validated details
            
        Raises:
            serializers.ValidationError: If details are invalid
        """
        # Ensure details is a dictionary if provided
        if value is not None and not isinstance(value, dict):
            raise serializers.ValidationError(_("Audit event details must be a JSON object."))
        return value


class AuditEventListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing audit events.
    
    This serializer is used for displaying audit event lists in admin interfaces.
    
    Permissions:
    - Read: Admin users can list audit events
    """
    
    user_email = serializers.SerializerMethodField()
    event_type_display = serializers.SerializerMethodField()
    severity_display = serializers.SerializerMethodField()
    
    def get_user_email(self, obj):
        """Get the email of the user if available."""
        return obj.user.email if obj.user else None
    
    def get_event_type_display(self, obj):
        """Get the display name of the event type."""
        return obj.get_event_type_display()
    
    def get_severity_display(self, obj):
        """Get the display name of the severity level."""
        return obj.get_severity_display()
    
    class Meta:
        model = AuditEvent
        fields = [
            'id', 'event_type', 'event_type_display', 'severity',
            'severity_display', 'user_email', 'resource_type',
            'action', 'created_at'
        ]
        read_only_fields = fields


class AuditEventDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed audit event information.
    
    This serializer is used for displaying detailed audit event information.
    
    Permissions:
    - Read: Admin users can view audit event details
    """
    
    user_details = UserListSerializer(source='user', read_only=True)
    event_type_display = serializers.SerializerMethodField()
    severity_display = serializers.SerializerMethodField()
    resource_type_display = serializers.SerializerMethodField()
    
    def get_event_type_display(self, obj):
        """Get the display name of the event type."""
        return obj.get_event_type_display()
    
    def get_severity_display(self, obj):
        """Get the display name of the severity level."""
        return obj.get_severity_display()
    
    def get_resource_type_display(self, obj):
        """Get the display name of the resource type."""
        return obj.get_resource_type_display()
    
    class Meta:
        model = AuditEvent
        fields = [
            'id', 'event_type', 'event_type_display', 'severity',
            'severity_display', 'user', 'user_details', 'resource_type',
            'resource_type_display', 'resource_id', 'action', 'details',
            'ip_address', 'user_agent', 'created_at'
        ]
        read_only_fields = fields


class AuditEventCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating audit events.
    
    This serializer is used when creating new audit event entries.
    
    Permissions:
    - Create: System operations only, not directly creatable by users
    """
    
    class Meta:
        model = AuditEvent
        fields = [
            'event_type', 'severity', 'user', 'resource_type',
            'resource_id', 'action', 'details', 'ip_address',
            'user_agent'
        ]
        extra_kwargs = {
            'severity': {'default': AuditEvent.SEVERITY_MEDIUM},
        }
    
    def validate_event_type(self, value):
        """
        Validate event type.
        
        Args:
            value: Event type to validate
            
        Returns:
            str: Validated event type
            
        Raises:
            serializers.ValidationError: If event type is invalid
        """
        valid_types = dict(AuditEvent.EVENT_TYPE_CHOICES).keys()
        if value not in valid_types:
            valid_types_str = ', '.join(valid_types)
            raise serializers.ValidationError(
                _("Invalid event type. Must be one of: %(valid_types)s") % {'valid_types': valid_types_str}
            )
        return value
    
    def validate_severity(self, value):
        """
        Validate severity level.
        
        Args:
            value: Severity level to validate
            
        Returns:
            str: Validated severity level
            
        Raises:
            serializers.ValidationError: If severity level is invalid
        """
        valid_severities = dict(AuditEvent.SEVERITY_CHOICES).keys()
        if value not in valid_severities:
            valid_severities_str = ', '.join(valid_severities)
            raise serializers.ValidationError(
                _("Invalid severity level. Must be one of: %(valid_severities)s") % {'valid_severities': valid_severities_str}
            )
        return value
    
    def validate_resource_type(self, value):
        """
        Validate resource type.
        
        Args:
            value: Resource type to validate
            
        Returns:
            str: Validated resource type
            
        Raises:
            serializers.ValidationError: If resource type is invalid
        """
        valid_resource_types = dict(AuditEvent.RESOURCE_TYPE_CHOICES).keys()
        if value not in valid_resource_types:
            valid_resource_types_str = ', '.join(valid_resource_types)
            raise serializers.ValidationError(
                _("Invalid resource type. Must be one of: %(valid_resource_types)s") % {'valid_resource_types': valid_resource_types_str}
            )
        return value
    
    def validate_action(self, value):
        """
        Validate audit event action.
        
        Args:
            value: Action to validate
            
        Returns:
            str: Validated action
            
        Raises:
            serializers.ValidationError: If action is invalid
        """
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError(_("Audit event action cannot be empty."))
        return value
