"""
Error Handler for Captive Portal.

This module provides custom error handling for the API.

TODO:
- Implement custom exception handler for DRF
- Add logging for exceptions
- Implement custom error responses
- Add handlers for different HTTP status codes
"""

import logging
from django.http import JsonResponse
from rest_framework.views import exception_handler

logger = logging.getLogger('captive_portal')


def custom_exception_handler(exc, context):
    """
    Custom exception handler for DRF.
    
    Args:
        exc: The exception object
        context: The context for the exception
        
    Returns:
        Response object with error details
    """
    # Call DRF's default exception handler first
    response = exception_handler(exc, context)
    
    # If DRF couldn't handle it, or we want to customize the response
    if response is not None:
        # TODO: Customize the response format
        # Add error code, more detailed message, etc.
        pass
    
    # Log the exception
    logger.error(f"Exception occurred: {exc}", exc_info=True)
    
    return response


def bad_request_handler(request, exception=None):
    """
    Handler for 400 Bad Request errors.
    
    Args:
        request: The request that caused the error
        exception: Optional exception that caused the error
        
    Returns:
        JsonResponse with error details
    """
    # TODO: Implement custom 400 error response
    return JsonResponse({
        'status_code': 400,
        'error': 'Bad Request',
        'message': 'The request was malformed or invalid.'
    }, status=400)


def permission_denied_handler(request, exception=None):
    """
    Handler for 403 Permission Denied errors.
    
    Args:
        request: The request that caused the error
        exception: Optional exception that caused the error
        
    Returns:
        JsonResponse with error details
    """
    # TODO: Implement custom 403 error response
    return JsonResponse({
        'status_code': 403,
        'error': 'Forbidden',
        'message': 'You do not have permission to access this resource.'
    }, status=403)


def not_found_handler(request, exception=None):
    """
    Handler for 404 Not Found errors.
    
    Args:
        request: The request that caused the error
        exception: Optional exception that caused the error
        
    Returns:
        JsonResponse with error details
    """
    # TODO: Implement custom 404 error response
    return JsonResponse({
        'status_code': 404,
        'error': 'Not Found',
        'message': 'The requested resource was not found.'
    }, status=404)


def server_error_handler(request, exception=None):
    """
    Handler for 500 Server Error errors.
    
    Args:
        request: The request that caused the error
        exception: Optional exception that caused the error
        
    Returns:
        JsonResponse with error details
    """
    # TODO: Implement custom 500 error response
    # Log the exception for debugging
    if exception:
        logger.error(f"500 error: {exception}", exc_info=True)
    
    return JsonResponse({
        'status_code': 500,
        'error': 'Internal Server Error',
        'message': 'An unexpected error occurred.'
    }, status=500)