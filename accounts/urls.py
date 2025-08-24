"""
URL patterns for the Accounts app.

This module defines the URL routing for all account-related endpoints.

TODO:
- Add URL patterns for authentication (login, logout, token refresh)
- Add URL patterns for registration and account activation
- Add URL patterns for profile management
- Add URL patterns for role management (admin only)
"""

from django.urls import path

from accounts.views import auth_view, registration_view, profile_view, role_view

urlpatterns = [
    # TODO: Add URL patterns for the accounts app
]