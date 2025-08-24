"""
Log Views for Captive Portal.

This module defines views for log retrieval.

TODO:
- Implement LogViewSet for retrieval operations
- Add filtering by log level, user, and date range
- Implement permission checks for log access
- Add pagination for large result sets
"""

from rest_framework import viewsets, filters
from rest_framework.permissions import IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend

from audit.models import Log
from audit.serializers import LogSerializer


class LogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API viewset for log retrieval.
    
    Allows admin users to retrieve and filter logs.
    """
    
    queryset = Log.objects.all()
    serializer_class = LogSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    
    # TODO: Implement filterset_fields and search_fields
    filterset_fields = ['actor', 'action', 'created_at']
    search_fields = ['action', 'details']
    ordering_fields = ['created_at', 'actor', 'action']
    ordering = ['-created_at']