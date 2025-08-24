"""
Plan Views for Captive Portal.

This module defines views for plan management.

TODO:
- Implement PlanViewSet for CRUD operations
- Add PublicPlanView for public plan listing
- Implement plan filtering and searching
- Add permission checks for plan management
"""

from rest_framework import viewsets, views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny

from billing.models import Plan
from billing.serializers import PlanSerializer


class PlanViewSet(viewsets.ModelViewSet):
    """
    API viewset for plan management.
    
    Allows admin users to perform CRUD operations on plans.
    """
    
    queryset = Plan.objects.all()
    serializer_class = PlanSerializer
    permission_classes = [IsAdminUser]
    
    # TODO: Implement plan management logic


class PublicPlanView(views.APIView):
    """
    API view for public plan listing.
    
    Allows anyone to view available plans.
    """
    
    permission_classes = [AllowAny]
    
    def get(self, request):
        """
        Handle GET request for public plan listing.
        
        Args:
            request: HTTP request object
            
        Returns:
            Response: HTTP response with available plans
        """
        # TODO: Implement public plan listing logic
        pass