"""
Custom Exceptions for Captive Portal.

This module defines custom exceptions used throughout the application.

TODO:
- Implement API-specific exceptions
- Add authentication and authorization exceptions
- Implement quota and limit exceptions
- Add validation exceptions
"""

from rest_framework.exceptions import APIException


class BaseAPIException(APIException):
    """Base exception for all API exceptions."""
    status_code = 500
    default_detail = 'A server error occurred.'
    default_code = 'server_error'


class AuthenticationFailedException(BaseAPIException):
    """Exception raised when authentication fails."""
    status_code = 401
    default_detail = 'Authentication failed.'
    default_code = 'authentication_failed'


class InvalidCredentialsException(BaseAPIException):
    """Exception raised when credentials are invalid."""
    status_code = 401
    default_detail = 'Invalid credentials provided.'
    default_code = 'invalid_credentials'


class AccountInactiveException(BaseAPIException):
    """Exception raised when an inactive account tries to authenticate."""
    status_code = 401
    default_detail = 'Account is inactive.'
    default_code = 'account_inactive'


class PermissionDeniedException(BaseAPIException):
    """Exception raised when a user does not have permission."""
    status_code = 403
    default_detail = 'You do not have permission to perform this action.'
    default_code = 'permission_denied'


class ResourceNotFoundException(BaseAPIException):
    """Exception raised when a requested resource is not found."""
    status_code = 404
    default_detail = 'Resource not found.'
    default_code = 'not_found'


class ValidationException(BaseAPIException):
    """Exception raised when validation fails."""
    status_code = 400
    default_detail = 'Validation failed.'
    default_code = 'validation_error'


class QuotaExceededException(BaseAPIException):
    """Exception raised when a user exceeds their quota."""
    status_code = 403
    default_detail = 'Quota exceeded.'
    default_code = 'quota_exceeded'


class RateLimitExceededException(BaseAPIException):
    """Exception raised when a rate limit is exceeded."""
    status_code = 429
    default_detail = 'Rate limit exceeded.'
    default_code = 'rate_limit_exceeded'


class InvalidTokenException(BaseAPIException):
    """Exception raised when a token is invalid."""
    status_code = 401
    default_detail = 'Invalid token.'
    default_code = 'invalid_token'


class ExpiredTokenException(BaseAPIException):
    """Exception raised when a token is expired."""
    status_code = 401
    default_detail = 'Token expired.'
    default_code = 'token_expired'