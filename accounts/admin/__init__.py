"""
Admin package for Accounts app.

This package contains admin configurations for User and Role models.
"""

from accounts.admin.user_admin import UserAdmin
from accounts.admin.role_admin import RoleAdmin

__all__ = ['UserAdmin', 'RoleAdmin']