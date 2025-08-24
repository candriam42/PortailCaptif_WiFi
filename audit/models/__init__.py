"""
Models package for Audit app.

This package contains the data models for logs and audit events.
"""

from audit.models.log_model import Log
from audit.models.audit_event_model import AuditEvent

__all__ = ['Log', 'AuditEvent']