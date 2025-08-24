"""
Views package for Accounts app.

This package contains views for handling user authentication, registration,
profile management, and role management.
"""

from accounts.views.auth_view import (
    LoginView,
    LogoutView,
    TokenRefreshView,
    TokenVerifyView,
)
from accounts.views.registration_view import (
    RegistrationView,
    VerifyEmailView,
)
from accounts.views.profile_view import (
    ProfileView,
    ChangePasswordView,
)
from accounts.views.role_view import (
    RoleViewSet,
)

__all__ = [
    'LoginView',
    'LogoutView',
    'TokenRefreshView',
    'TokenVerifyView',
    'RegistrationView',
    'VerifyEmailView',
    'ProfileView',
    'ChangePasswordView',
    'RoleViewSet',
]