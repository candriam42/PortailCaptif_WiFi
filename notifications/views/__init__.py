"""
Views package for Notifications app.

This package contains views for handling notification management
and notification template management.
"""

from notifications.views.notification_view import (
    NotificationViewSet,
    UserNotificationView,
    MarkNotificationView,
)
from notifications.views.notification_template_view import (
    NotificationTemplateViewSet,
)

__all__ = [
    'NotificationViewSet',
    'UserNotificationView',
    'MarkNotificationView',
    'NotificationTemplateViewSet',
]