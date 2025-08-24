"""
Models package for Accounts app.

This package contains the data models for user accounts and roles.
"""

from accounts.models.user_model import User
from accounts.models.role_model import Role

__all__ = ['User', 'Role']