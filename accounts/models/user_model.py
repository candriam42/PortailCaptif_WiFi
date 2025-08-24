"""
User Model for Captive Portal.

This module defines the User model which extends Django's AbstractBaseUser
with custom fields and methods for the captive portal system.

TODO:
- Implement custom User model with required fields
- Add password hashing with Argon2
- Implement email validation
- Add role-based permissions
- Implement user status tracking (active, validated)
"""


"""
User Model for Captive Portal.

This module defines the User model which extends Django's AbstractBaseUser
with custom fields and methods for the captive portal system.
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import EmailValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    """
    Custom manager for User model.
    
    Provides helper methods for creating users and superusers.
    """
    
    def create_user(self, email, first_name, last_name, password=None, **extra_fields):
        """
        Create and save a regular user.
        
        Args:
            email: User's email address
            first_name: User's first name
            last_name: User's last name
            password: User's password
            extra_fields: Additional fields for the user
            
        Returns:
            User: The created user object
            
        Raises:
            ValueError: If email, first_name, or last_name is not provided
        """
        if not email:
            raise ValueError(_('Users must have an email address'))
        if not first_name:
            raise ValueError(_('Users must have a first name'))
        if not last_name:
            raise ValueError(_('Users must have a last name'))
        
        email = self.normalize_email(email)
        user = self.model(
            email=email,
            first_name=first_name,
            last_name=last_name,
            **extra_fields
        )
        
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
            
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, first_name, last_name, password, **extra_fields):
        """
        Create and save a superuser.
        
        Args:
            email: User's email address
            first_name: User's first name
            last_name: User's last name
            password: User's password
            extra_fields: Additional fields for the user
            
        Returns:
            User: The created superuser object
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_validated', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        
        return self.create_user(email, first_name, last_name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model for the Captive Portal.
    
    Extends Django's AbstractBaseUser to provide custom user fields
    and authentication based on email instead of username.
    """
    
    email = models.EmailField(
        _('email address'),
        max_length=255,
        unique=True,
        validators=[EmailValidator(message=_('Enter a valid email address.'))]
    )
    first_name = models.CharField(_('first name'), max_length=150)
    last_name = models.CharField(_('last name'), max_length=150)
    phone = models.CharField(
        _('phone number'),
        max_length=20,
        blank=True,
        null=True,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message=_('Phone number must be entered in the format: "+999999999". Up to 15 digits allowed.')
            )
        ]
    )
    
    is_active = models.BooleanField(
        _('active'),
        default=True,
        help_text=_('Designates whether this user should be treated as active. '
                    'Unselect this instead of deleting accounts.')
    )
    is_validated = models.BooleanField(
        _('validated'),
        default=False,
        help_text=_('Designates whether this user has validated their email address.')
    )
    is_staff = models.BooleanField(
        _('staff status'),
        default=False,
        help_text=_('Designates whether the user can log into the admin site.')
    )
    
    role = models.ForeignKey(
        'accounts.Role',
        on_delete=models.SET_NULL,
        related_name='users',
        null=True,
        blank=True,
        verbose_name=_('role')
    )
    
    created_at = models.DateTimeField(_('created at'), default=timezone.now)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    class Meta:
        """Meta options for the User model."""
        db_table = 'users'
        verbose_name = _('user')
        verbose_name_plural = _('users')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email'], name='user_email_idx'),
            models.Index(fields=['created_at'], name='user_created_at_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the user."""
        return self.email
    
    def get_full_name(self):
        """Return the user's full name."""
        return f"{self.first_name} {self.last_name}"
    
    def get_short_name(self):
        """Return the user's short name."""
        return self.first_name
    
    def email_user(self, subject, message, from_email=None, **kwargs):
        """Send an email to this user."""
        from django.core.mail import send_mail
        send_mail(subject, message, from_email, [self.email], **kwargs)
        
    def validate_email(self):
        """Mark the user's email as validated."""
        self.is_validated = True
        self.save(update_fields=['is_validated'])
        
    def is_subscriber(self):
        """Check if the user has a subscriber role."""
        return self.role and self.role.name == 'subscriber'
    
    def is_guest(self):
        """Check if the user has a guest role."""
        return self.role and self.role.name == 'guest'
    
    def is_admin_user(self):
        """Check if the user has an admin role."""
        return self.role and self.role.name == 'admin'
    
    def is_superadmin(self):
        """Check if the user has a superadmin role."""
        return self.role and self.role.name == 'superadmin'
