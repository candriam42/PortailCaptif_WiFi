"""
URL patterns for the Notifications app.

This module defines the URL routing for all notification-related endpoints.

TODO:
- Add URL patterns for notification retrieval
- Add URL patterns for notification settings
- Add URL patterns for notification marking (read/unread)
"""

from django.urls import path

from notifications.views import notification_view, notification_template_view

urlpatterns = [
    # TODO: Add URL patterns for the notifications app
]