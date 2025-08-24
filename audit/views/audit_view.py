"""
Audit Views for Captive Portal.

This module defines views for audit event retrieval.

TODO:
- Implement AuditEventViewSet for retrieval operations
- Add filtering by event type, user, and date range
- Implement permission checks for audit event access
- Add pagination for large result sets
"""

from rest_framework import viewsets, filters
from rest_framework.permissions import IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend

from audit.models import AuditEvent
from audit.serializers import AuditEventSerializer


class AuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API viewset for audit event retrieval.
    
    Allows admin users to retrieve and filter audit events.
    """
    
    queryset = AuditEvent.objects.all()
    serializer_class = AuditEventSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    
    # TODO: Implement filterset_fields and search_fields
    filterset_fields = ['event_type', 'user', 'resource_type', 'action', 'created_at']
    search_fields = ['event_type', 'action', 'details']
    ordering_fields = ['created_at', 'event_type', 'user', 'resource_type', 'action']
    ordering = ['-created_at']