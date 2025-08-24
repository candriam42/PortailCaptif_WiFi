"""
Serializers package for Notifications app.

This package contains serializers for notification and notification template models.
"""

from notifications.serializers.notification_serializer import NotificationSerializer
from notifications.serializers.notification_template_serializer import NotificationTemplateSerializer

__all__ = ['NotificationSerializer', 'NotificationTemplateSerializer']