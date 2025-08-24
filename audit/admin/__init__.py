"""
Admin package for Audit app.

This package contains admin configurations for Log and AuditEvent models.
"""

from audit.admin.log_admin import LogAdmin
from audit.admin.audit_event_admin import AuditEventAdmin

__all__ = ['LogAdmin', 'AuditEventAdmin']