"""
Models package for Notifications app.

This package contains the data models for notifications and notification templates.
"""

from notifications.models.notification_model import Notification
from notifications.models.notification_template_model import NotificationTemplate

__all__ = ['Notification', 'NotificationTemplate']