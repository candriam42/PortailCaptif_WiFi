"""
Admin package for Notifications app.

This package contains admin configurations for Notification and NotificationTemplate models.
"""

from notifications.admin.notification_admin import NotificationAdmin
from notifications.admin.notification_template_admin import NotificationTemplateAdmin

__all__ = ['NotificationAdmin', 'NotificationTemplateAdmin']