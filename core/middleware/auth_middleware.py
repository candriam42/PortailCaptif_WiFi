"""
Authentication Middleware for Captive Portal.

This middleware handles JWT token validation, extraction and authentication
for all protected API endpoints.

TODO:
- Implement JWT token validation and extraction
- Add handling for expired tokens
- Implement refresh token rotation for security
"""

from django.utils.functional import SimpleLazyObject
from rest_framework_simplejwt.authentication import JWTAuthentication


class JWTAuthenticationMiddleware:
    """
    Middleware for JWT authentication.
    
    Extracts and validates JWT tokens from requests before they reach the views.
    """
    
    def __init__(self, get_response):
        """Initialize the middleware with the get_response function."""
        self.get_response = get_response
    
    def __call__(self, request):
        """
        Process the request before it reaches the view.
        
        Args:
            request: The HTTP request object
            
        Returns:
            The HTTP response from the view
        """
        # TODO: Implement JWT token extraction and validation
        return self.get_response(request)