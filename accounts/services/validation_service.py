"""
Validation Service for Captive Portal.

This module provides services for validating user data.

TODO:
- Implement email validation
- Add phone number validation
- Implement password validation
- Add username validation
"""

"""
Validation Service for Captive Portal.

This module provides services for validating user data such as email addresses,
phone numbers, passwords, and usernames. It ensures that user-provided data
meets the required standards and formats.
"""

import re
import logging
from typing import Tuple, Optional, Union, Dict

from django.conf import settings
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from accounts.models import User

logger = logging.getLogger('captive_portal')


class ValidationService:
    """
    Service for validating user data.
    
    This service provides methods for validating different types of user data
    such as email addresses, phone numbers, passwords, and usernames.
    It ensures data integrity and security by enforcing proper validation rules.
    """
    
    # Password validation settings
    PASSWORD_MIN_LENGTH = 10
    PASSWORD_MAX_LENGTH = 128
    PASSWORD_REQUIRE_UPPERCASE = True
    PASSWORD_REQUIRE_LOWERCASE = True
    PASSWORD_REQUIRE_DIGIT = True
    PASSWORD_REQUIRE_SPECIAL = True
    
    # Common passwords to reject (top 20 most common)
    COMMON_PASSWORDS = [
        '123456', 'password', '12345678', 'qwerty', '123456789', '12345', '1234',
        '111111', '1234567', 'dragon', '123123', 'baseball', 'abc123', 'football',
        'monkey', 'letmein', '696969', 'shadow', 'master', '666666'
    ]
    
    # Phone number pattern (international format)
    PHONE_PATTERN = r'^\+?[1-9]\d{1,14}$'
    
    @classmethod
    def validate_email(cls, email: str) -> Tuple[bool, Optional[str]]:
        """
        Validate an email address.
        
        Args:
            email: Email address to validate
            
        Returns:
            Tuple containing:
                - Validation result (True if valid)
                - Error message if validation failed, None otherwise
        """
        if not email:
            return False, _("Email address is required.")
        
        email = email.lower().strip()
        
        try:
            # Use Django's built-in email validator
            validate_email(email)
            
            # Additional validation for domain
            domain = email.split('@')[-1]
            
            # Check for disposable email domains if configured
            disposable_domains = getattr(settings, 'DISPOSABLE_EMAIL_DOMAINS', [])
            if disposable_domains and domain in disposable_domains:
                return False, _("Disposable email addresses are not allowed.")
            
            # Check for domain MX records if required
            if getattr(settings, 'VALIDATE_EMAIL_DOMAIN', False):
                try:
                    import dns.resolver
                    dns.resolver.resolve(domain, 'MX')
                except Exception:
                    return False, _("The domain of this email address is invalid or does not accept emails.")
            
            # Check if email already exists in database
            if User.objects.filter(email=email).exists():
                return False, _("This email address is already in use.")
            
            return True, None
            
        except ValidationError:
            return False, _("Enter a valid email address.")
        except Exception as e:
            logger.error(f"Email validation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while validating the email address.")
    
    @classmethod
    def validate_phone(cls, phone: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate a phone number.
        
        Args:
            phone: Phone number to validate
            
        Returns:
            Tuple containing:
                - Validation result (True if valid)
                - Error message if validation failed, None otherwise
        """
        # Phone is optional, so None or empty string is valid
        if not phone:
            return True, None
        
        # Remove spaces, dashes, parentheses
        clean_phone = re.sub(r'[\s\-\(\)]', '', phone)
        
        # Check against pattern
        if not re.match(cls.PHONE_PATTERN, clean_phone):
            return False, _("Enter a valid phone number (e.g., +1234567890).")
        
        return True, None
    
    @classmethod
    def validate_password(cls, password: str, user: Optional[User] = None) -> Tuple[bool, Optional[str]]:
        """
        Validate a password.
        
        Args:
            password: Password to validate
            user: Optional user object to check for personal information
            
        Returns:
            Tuple containing:
                - Validation result (True if valid)
                - Error message if validation failed, None otherwise
        """
        if not password:
            return False, _("Password is required.")
        
        # Check length
        if len(password) < cls.PASSWORD_MIN_LENGTH:
            return False, _("Password must be at least %(min_length)d characters long.") % {
                'min_length': cls.PASSWORD_MIN_LENGTH
            }
        
        if len(password) > cls.PASSWORD_MAX_LENGTH:
            return False, _("Password must be at most %(max_length)d characters long.") % {
                'max_length': cls.PASSWORD_MAX_LENGTH
            }
        
        # Check for uppercase letter
        if cls.PASSWORD_REQUIRE_UPPERCASE and not any(c.isupper() for c in password):
            return False, _("Password must contain at least one uppercase letter.")
        
        # Check for lowercase letter
        if cls.PASSWORD_REQUIRE_LOWERCASE and not any(c.islower() for c in password):
            return False, _("Password must contain at least one lowercase letter.")
        
        # Check for digit
        if cls.PASSWORD_REQUIRE_DIGIT and not any(c.isdigit() for c in password):
            return False, _("Password must contain at least one digit.")
        
        # Check for special character
        if cls.PASSWORD_REQUIRE_SPECIAL and not any(not c.isalnum() for c in password):
            return False, _("Password must contain at least one special character.")
        
        # Check if password is too common
        if password.lower() in cls.COMMON_PASSWORDS:
            return False, _("This password is too common. Please choose a more secure password.")
        
        # Check for user's personal information
        if user:
            personal_info = [
                user.email.split('@')[0].lower() if user.email else '',
                user.first_name.lower() if user.first_name else '',
                user.last_name.lower() if user.last_name else '',
            ]
            
            for info in personal_info:
                if info and len(info) > 2 and info in password.lower():
                    return False, _("Password cannot contain your personal information.")
        
        # Check for sequential characters
        for i in range(len(password) - 2):
            if ord(password[i]) + 1 == ord(password[i+1]) and ord(password[i+1]) + 1 == ord(password[i+2]):
                return False, _("Password contains sequential characters. Please use a more complex password.")
        
        # Check for repeated characters
        if any(password[i] == password[i+1] == password[i+2] for i in range(len(password) - 2)):
            return False, _("Password contains repeated characters. Please use a more complex password.")
        
        return True, None
    
    @classmethod
    def validate_username(cls, username: str) -> Tuple[bool, Optional[str]]:
        """
        Validate a username.
        
        Args:
            username: Username to validate
            
        Returns:
            Tuple containing:
                - Validation result (True if valid)
                - Error message if validation failed, None otherwise
        """
        if not username:
            return False, _("Username is required.")
        
        # Check length
        if len(username) < 3:
            return False, _("Username must be at least 3 characters long.")
        
        if len(username) > 30:
            return False, _("Username must be at most 30 characters long.")
        
        # Check for valid characters (alphanumeric, underscore, hyphen)
        if not re.match(r'^[a-zA-Z0-9_\-]+$', username):
            return False, _("Username can only contain letters, numbers, underscores, and hyphens.")
        
        # Check that username doesn't start or end with special characters
        if not username[0].isalnum() or not username[-1].isalnum():
            return False, _("Username must start and end with a letter or number.")
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            return False, _("This username is already in use.")
        
        # Check for reserved usernames
        reserved_usernames = getattr(settings, 'RESERVED_USERNAMES', [
            'admin', 'administrator', 'root', 'system', 'user', 'guest', 'support',
            'info', 'contact', 'help', 'staff', 'webmaster', 'security'
        ])
        
        if username.lower() in reserved_usernames:
            return False, _("This username is reserved and cannot be used.")
        
        return True, None
    
    @classmethod
    def validate_registration_data(cls, data: Dict[str, Union[str, bool]]) -> Dict[str, str]:
        """
        Validate complete registration data.
        
        Args:
            data: Dictionary containing registration data
            
        Returns:
            Dictionary of validation errors, empty if data is valid
        """
        errors = {}
        
        # Validate email
        email = data.get('email', '')
        email_valid, email_error = cls.validate_email(email)
        if not email_valid:
            errors['email'] = email_error
        
        # Validate password
        password = data.get('password', '')
        password_valid, password_error = cls.validate_password(password)
        if not password_valid:
            errors['password'] = password_error
        
        # Validate password confirmation
        password_confirm = data.get('password_confirm', '')
        if password != password_confirm:
            errors['password_confirm'] = _("Passwords do not match.")
        
        # Validate first name
        if not data.get('first_name', '').strip():
            errors['first_name'] = _("First name is required.")
        
        # Validate last name
        if not data.get('last_name', '').strip():
            errors['last_name'] = _("Last name is required.")
        
        # Validate phone if provided
        phone = data.get('phone', '')
        if phone:
            phone_valid, phone_error = cls.validate_phone(phone)
            if not phone_valid:
                errors['phone'] = phone_error
        
        # Validate terms acceptance
        if not data.get('terms_accepted', False):
            errors['terms_accepted'] = _("You must accept the terms and conditions.")
        
        return errors
