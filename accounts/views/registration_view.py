"""
Registration Views for Captive Portal.

This module defines views for user registration and account activation.

TODO:
- Implement RegistrationView for user registration
- Add VerifyEmailView for email verification
- Implement ResendVerificationView for resending verification emails
- Add validation for user data
- Implement integration with email service
"""

from rest_framework import status, views
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from accounts.serializers import UserSerializer


class RegistrationView(views.APIView):
    """
    API view for user registration.
    
    Creates a new user account and sends verification email.
    """
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """
        Handle POST request for user registration.
        
        Args:
            request: HTTP request object
            
        Returns:
            Response: HTTP response indicating registration status
        """
        # TODO: Implement registration logic
        pass


class VerifyEmailView(views.APIView):
    """
    API view for email verification.
    
    Verifies a user's email address using a token.
    """
    
    permission_classes = [AllowAny]
    
    def get(self, request, token):
        """
        Handle GET request for email verification.
        
        Args:
            request: HTTP request object
            token: Verification token
            
        Returns:
            Response: HTTP response indicating verification status
        """
        # TODO: Implement email verification logic
        pass