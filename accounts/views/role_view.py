"""
Role Views for Captive Portal.

This module defines views for role management.

TODO:
- Implement RoleViewSet for CRUD operations on roles
- Add permission checks for role management
- Implement role assignment to users
"""

from rest_framework import viewsets
from rest_framework.permissions import IsAdminUser

from accounts.models import Role
from accounts.serializers import RoleSerializer


class RoleViewSet(viewsets.ModelViewSet):
    """
    API viewset for role management.
    
    Allows admin users to perform CRUD operations on roles.
    """
    
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAdminUser]
    
    # TODO: Implement role management logic