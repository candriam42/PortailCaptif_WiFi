"""
Notification Serializer for Captive Portal.

This module defines serializers for the Notification model.

TODO:
- Implement NotificationSerializer for full model
- Add NotificationCreateSerializer for notification creation
- Implement NotificationUpdateSerializer for notification updates
- Add field validation
"""

"""
Notification Serializer for Captive Portal.

This module defines serializers for the Notification model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from notifications.models import Notification
from accounts.serializers.user_serializer import UserListSerializer


class NotificationSerializer(serializers.ModelSerializer):
    """
    Serializer for Notification model.
    
    This serializer is used for notification management operations.
    
    Permissions:
    - Read: Admin users can read all notifications, users can read their own
    - Write: System operations only, not directly modifiable by users
    """
    
    user_details = UserListSerializer(source='user', read_only=True)
    type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    category_display = serializers.SerializerMethodField()
    priority_display = serializers.SerializerMethodField()
    
    def get_type_display(self, obj):
        """Get the display name of the notification type."""
        return obj.get_type_display()
    
    def get_status_display(self, obj):
        """Get the display name of the notification status."""
        return obj.get_status_display()
    
    def get_category_display(self, obj):
        """Get the display name of the notification category."""
        return obj.get_category_display()
    
    def get_priority_display(self, obj):
        """Get the display name of the notification priority."""
        return obj.get_priority_display()
    
    class Meta:
        model = Notification
        fields = [
            'id', 'user', 'user_details', 'type', 'type_display',
            'category', 'category_display', 'priority', 'priority_display',
            'subject', 'message', 'status', 'status_display', 'template',
            'data', 'external_id', 'sent_at', 'delivered_at',
            'read_at', 'created_at'
        ]
        read_only_fields = [
            'id', 'sent_at', 'delivered_at', 'read_at', 'created_at'
        ]
    
    def validate_type(self, value):
        """
        Validate notification type.
        
        Args:
            value: Notification type to validate
            
        Returns:
            str: Validated notification type
            
        Raises:
            serializers.ValidationError: If notification type is invalid
        """
        valid_types = dict(Notification.TYPE_CHOICES).keys()
        if value not in valid_types:
            valid_types_str = ', '.join(valid_types)
            raise serializers.ValidationError(
                _("Invalid notification type. Must be one of: %(valid_types)s") % {'valid_types': valid_types_str}
            )
        return value
    
    def validate_category(self, value):
        """
        Validate notification category.
        
        Args:
            value: Notification category to validate
            
        Returns:
            str: Validated notification category
            
        Raises:
            serializers.ValidationError: If notification category is invalid
        """
        valid_categories = dict(Notification.CATEGORY_CHOICES).keys()
        if value not in valid_categories:
            valid_categories_str = ', '.join(valid_categories)
            raise serializers.ValidationError(
                _("Invalid notification category. Must be one of: %(valid_categories)s") % {'valid_categories': valid_categories_str}
            )
        return value
    
    def validate_priority(self, value):
        """
        Validate notification priority.
        
        Args:
            value: Notification priority to validate
            
        Returns:
            str: Validated notification priority
            
        Raises:
            serializers.ValidationError: If notification priority is invalid
        """
        valid_priorities = dict(Notification.PRIORITY_CHOICES).keys()
        if value not in valid_priorities:
            valid_priorities_str = ', '.join(valid_priorities)
            raise serializers.ValidationError(
                _("Invalid notification priority. Must be one of: %(valid_priorities)s") % {'valid_priorities': valid_priorities_str}
            )
        return value
    
    def validate_status(self, value):
        """
        Validate notification status.
        
        Args:
            value: Notification status to validate
            
        Returns:
            str: Validated notification status
            
        Raises:
            serializers.ValidationError: If notification status is invalid
        """
        valid_statuses = dict(Notification.STATUS_CHOICES).keys()
        if value not in valid_statuses:
            valid_statuses_str = ', '.join(valid_statuses)
            raise serializers.ValidationError(
                _("Invalid notification status. Must be one of: %(valid_statuses)s") % {'valid_statuses': valid_statuses_str}
            )
        return value
    
    def validate_message(self, value):
        """
        Validate notification message.
        
        Args:
            value: Notification message to validate
            
        Returns:
            str: Validated notification message
            
        Raises:
            serializers.ValidationError: If notification message is invalid
        """
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError(_("Notification message cannot be empty."))
        return value
    
    def validate(self, data):
        """
        Validate the complete notification data.
        
        Args:
            data: Notification data to validate
            
        Returns:
            dict: Validated notification data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Check that email notifications have a subject
        if 'type' in data and data['type'] == Notification.TYPE_EMAIL and (
            'subject' not in data or not data['subject']):
            raise serializers.ValidationError({
                'subject': _("Subject is required for email notifications.")
            })
        
        # Validate status transitions for existing notifications
        if self.instance and 'status' in data:
            old_status = self.instance.status
            new_status = data['status']
            
            # Define valid status transitions
            valid_transitions = {
                Notification.STATUS_PENDING: [Notification.STATUS_SENT, Notification.STATUS_FAILED],
                Notification.STATUS_SENT: [Notification.STATUS_DELIVERED, Notification.STATUS_FAILED],
                Notification.STATUS_DELIVERED: [Notification.STATUS_READ],
                Notification.STATUS_FAILED: [Notification.STATUS_PENDING],
                Notification.STATUS_READ: [],  # No transitions from read
            }
            
            if new_status not in valid_transitions[old_status]:
                valid_transitions_str = ', '.join(valid_transitions[old_status])
                raise serializers.ValidationError({
                    'status': _("Invalid status transition. From '%(old)s', valid transitions are: %(valid)s") % {
                        'old': old_status,
                        'valid': valid_transitions_str or _("none")
                    }
                })
        
        return data


class NotificationCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating notifications.
    
    This serializer is used when creating new notifications.
    
    Permissions:
    - Create: System operations only, not directly creatable by users
    """
    
    class Meta:
        model = Notification
        fields = [
            'user', 'type', 'category', 'priority',
            'subject', 'message', 'template', 'data'
        ]
        extra_kwargs = {
            'category': {'default': Notification.CATEGORY_SYSTEM},
            'priority': {'default': Notification.PRIORITY_NORMAL},
        }
    
    def validate_type(self, value):
        """
        Validate notification type.
        
        Args:
            value: Notification type to validate
            
        Returns:
            str: Validated notification type
            
        Raises:
            serializers.ValidationError: If notification type is invalid
        """
        valid_types = dict(Notification.TYPE_CHOICES).keys()
        if value not in valid_types:
            valid_types_str = ', '.join(valid_types)
            raise serializers.ValidationError(
                                _("Invalid notification type. Must be one of: %(valid_types)s") % {'valid_types': valid_types_str}
            )
        return value
    
    def validate_category(self, value):
        """
        Validate notification category.
        
        Args:
            value: Notification category to validate
            
        Returns:
            str: Validated notification category
            
        Raises:
            serializers.ValidationError: If notification category is invalid
        """
        valid_categories = dict(Notification.CATEGORY_CHOICES).keys()
        if value not in valid_categories:
            valid_categories_str = ', '.join(valid_categories)
            raise serializers.ValidationError(
                _("Invalid notification category. Must be one of: %(valid_categories)s") % {'valid_categories': valid_categories_str}
            )
        return value
    
    def validate_priority(self, value):
        """
        Validate notification priority.
        
        Args:
            value: Notification priority to validate
            
        Returns:
            str: Validated notification priority
            
        Raises:
            serializers.ValidationError: If notification priority is invalid
        """
        valid_priorities = dict(Notification.PRIORITY_CHOICES).keys()
        if value not in valid_priorities:
            valid_priorities_str = ', '.join(valid_priorities)
            raise serializers.ValidationError(
                _("Invalid notification priority. Must be one of: %(valid_priorities)s") % {'valid_priorities': valid_priorities_str}
            )
        return value
    
    def validate_message(self, value):
        """
        Validate notification message.
        
        Args:
            value: Notification message to validate
            
        Returns:
            str: Validated notification message
            
        Raises:
            serializers.ValidationError: If notification message is invalid
        """
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError(_("Notification message cannot be empty."))
        return value
    
    def validate(self, data):
        """
        Validate the complete notification data.
        
        Args:
            data: Notification data to validate
            
        Returns:
            dict: Validated notification data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Check that email notifications have a subject
        if data.get('type') == Notification.TYPE_EMAIL and not data.get('subject'):
            raise serializers.ValidationError({
                'subject': _("Subject is required for email notifications.")
            })
        
        # Set default status for new notifications
        data['status'] = Notification.STATUS_PENDING
        
        return data
    
    def create(self, validated_data):
        """
        Create a new notification.
        
        Args:
            validated_data: Validated data for notification creation
            
        Returns:
            Notification: Created notification object
        """
        # Set default values
        if 'status' not in validated_data:
            validated_data['status'] = Notification.STATUS_PENDING
            
        return super().create(validated_data)


class NotificationUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating notification status.
    
    This serializer is used for updating notification status.
    
    Permissions:
    - Update: System operations for status transitions, users can mark their own notifications as read
    """
    
    class Meta:
        model = Notification
        fields = ['status', 'external_id', 'sent_at', 'delivered_at', 'read_at']
    
    def validate_status(self, value):
        """
        Validate notification status.
        
        Args:
            value: Notification status to validate
            
        Returns:
            str: Validated notification status
            
        Raises:
            serializers.ValidationError: If notification status is invalid
        """
        valid_statuses = dict(Notification.STATUS_CHOICES).keys()
        if value not in valid_statuses:
            valid_statuses_str = ', '.join(valid_statuses)
            raise serializers.ValidationError(
                _("Invalid notification status. Must be one of: %(valid_statuses)s") % {'valid_statuses': valid_statuses_str}
            )
        return value
    
    def validate(self, data):
        """
        Validate the notification update data.
        
        Args:
            data: Notification update data to validate
            
        Returns:
            dict: Validated notification update data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Validate status transitions
        if 'status' in data:
            old_status = self.instance.status
            new_status = data['status']
            
            # Define valid status transitions
            valid_transitions = {
                Notification.STATUS_PENDING: [Notification.STATUS_SENT, Notification.STATUS_FAILED],
                Notification.STATUS_SENT: [Notification.STATUS_DELIVERED, Notification.STATUS_FAILED],
                Notification.STATUS_DELIVERED: [Notification.STATUS_READ],
                Notification.STATUS_FAILED: [Notification.STATUS_PENDING],
                Notification.STATUS_READ: [],  # No transitions from read
            }
            
            if new_status not in valid_transitions[old_status]:
                valid_transitions_str = ', '.join(valid_transitions[old_status])
                raise serializers.ValidationError({
                    'status': _("Invalid status transition. From '%(old)s', valid transitions are: %(valid)s") % {
                        'old': old_status,
                        'valid': valid_transitions_str or _("none")
                    }
                })
                
            # Set timestamp based on new status
            if new_status == Notification.STATUS_SENT and not data.get('sent_at'):
                from django.utils import timezone
                data['sent_at'] = timezone.now()
            elif new_status == Notification.STATUS_DELIVERED and not data.get('delivered_at'):
                from django.utils import timezone
                data['delivered_at'] = timezone.now()
            elif new_status == Notification.STATUS_READ and not data.get('read_at'):
                from django.utils import timezone
                data['read_at'] = timezone.now()
        
        return data


class UserNotificationSerializer(serializers.ModelSerializer):
    """
    Serializer for displaying notifications to users.
    
    This serializer is used for users to view their own notifications.
    
    Permissions:
    - Read: Users can read their own notifications
    """
    
    type_display = serializers.SerializerMethodField()
    category_display = serializers.SerializerMethodField()
    is_read = serializers.SerializerMethodField()
    
    def get_type_display(self, obj):
        """Get the display name of the notification type."""
        return obj.get_type_display()
    
    def get_category_display(self, obj):
        """Get the display name of the notification category."""
        return obj.get_category_display()
    
    def get_is_read(self, obj):
        """Check if the notification has been read."""
        return obj.is_read
    
    class Meta:
        model = Notification
        fields = [
            'id', 'type', 'type_display', 'category', 'category_display',
            'subject', 'message', 'is_read', 'created_at', 'sent_at', 'read_at'
        ]
        read_only_fields = fields


class MarkNotificationSerializer(serializers.Serializer):
    """
    Serializer for marking notifications as read or unread.
    
    This serializer is used when users mark their notifications.
    
    Permissions:
    - Update: Users can mark their own notifications
    """
    
    ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
        help_text=_('List of notification IDs to mark')
    )
    action = serializers.ChoiceField(
        choices=['read', 'unread'],
        required=True,
        help_text=_('Action to perform on the notifications')
    )
    
    def validate_ids(self, value):
        """
        Validate notification IDs.
        
        Args:
            value: List of notification IDs to validate
            
        Returns:
            list: Validated notification IDs
            
        Raises:
            serializers.ValidationError: If any ID is invalid
        """
        if not value:
            raise serializers.ValidationError(_("At least one notification ID is required."))
            
        # Check if all IDs exist for the user
        user = self.context.get('request').user
        user_notification_ids = set(Notification.objects.filter(
            user=user, id__in=value
        ).values_list('id', flat=True))
        
        invalid_ids = [id for id in value if id not in user_notification_ids]
        if invalid_ids:
            raise serializers.ValidationError(
                _("Invalid notification IDs: %(ids)s") % {'ids': ", ".join(map(str, invalid_ids))}
            )
            
        return value
