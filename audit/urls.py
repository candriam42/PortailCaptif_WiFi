"""
URL patterns for the Audit app.

This module defines the URL routing for all audit-related endpoints.

TODO:
- Add URL patterns for log retrieval
- Add URL patterns for audit event retrieval
- Add URL patterns for log filtering
"""

from django.urls import path

from audit.views import audit_view, log_view

urlpatterns = [
    # TODO: Add URL patterns for the audit app
]