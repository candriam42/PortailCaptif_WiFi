"""
Role Service for Captive Portal.

This module provides services for role management.

TODO:
- Implement role creation and management
- Add role assignment to users
- Implement role hierarchy
- Add permission checking
"""

"""
Role Service for Captive Portal.

This module provides services for role management, including
role creation, assignment, and permission checking.
"""

import logging
from typing import Dict, Tuple, Optional, Union, List, Any

from django.db import transaction
from django.utils.translation import gettext_lazy as _

from accounts.models import Role, User
from audit.services.audit_service import AuditService

logger = logging.getLogger('captive_portal')


class RoleService:
    """
    Service for role management.
    
    This service handles all role-related functionality including
    role creation, assignment, and permission checking. It ensures
    that roles are properly managed and secured.
    """
    
    @classmethod
    @transaction.atomic
    def create_role(cls, role_data: Dict[str, Any], created_by: User) -> Tuple[bool, Union[Role, str]]:
        """
        Create a new role.
        
        Args:
            role_data: Dictionary containing role data
            created_by: User creating the role
            
        Returns:
            Tuple containing:
                - Success flag (True if role creation successful)
                - Role object if successful, error message if failed
        """
        try:
            # Validate required fields
            name = role_data.get('name', '').strip()
            description = role_data.get('description', '').strip()
            
            if not name:
                return False, _("Role name is required.")
            
            # Check if role name is valid
            valid_names = dict(Role.ROLE_CHOICES).keys()
            if name not in valid_names:
                valid_names_str = ', '.join(valid_names)
                return False, _("Invalid role name. Must be one of: %(valid_names)s") % {'valid_names': valid_names_str}
            
            # Check if role already exists
            if Role.objects.filter(name=name).exists():
                return False, _("A role with this name already exists.")
            
            # Create the role
            role = Role.objects.create(
                name=name,
                description=description
            )
            
            # Log the role creation
            AuditService.record_data_modification(
                user=created_by,
                action='role_creation',
                resource_type='role',
                resource_id=str(role.id),
                details={"name": name}
            )
            
            return True, role
            
        except Exception as e:
            logger.error(f"Role creation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while creating the role. Please try again.")
    
    @classmethod
    @transaction.atomic
    def update_role(cls, role_id: int, role_data: Dict[str, Any], updated_by: User) -> Tuple[bool, Union[Role, str]]:
        """
        Update an existing role.
        
        Args:
            role_id: ID of the role to update
            role_data: Dictionary containing updated role data
            updated_by: User updating the role
            
        Returns:
            Tuple containing:
                - Success flag (True if role update successful)
                - Role object if successful, error message if failed
        """
                try:
            # Check if role exists
            try:
                role = Role.objects.get(id=role_id)
            except Role.DoesNotExist:
                return False, _("Role not found.")
            
            # Validate fields
            description = role_data.get('description')
            
            # Check if name is being updated (if provided)
            if 'name' in role_data:
                name = role_data.get('name', '').strip()
                
                if not name:
                    return False, _("Role name is required.")
                
                # Check if role name is valid
                valid_names = dict(Role.ROLE_CHOICES).keys()
                if name not in valid_names:
                    valid_names_str = ', '.join(valid_names)
                    return False, _("Invalid role name. Must be one of: %(valid_names)s") % {'valid_names': valid_names_str}
                
                # Check if new name already exists (excluding this role)
                if name != role.name and Role.objects.filter(name=name).exists():
                    return False, _("A role with this name already exists.")
                
                # Only superadmins can change role names
                if not updated_by.is_superuser:
                    return False, _("Only superadmins can change role names.")
                
                role.name = name
            
            # Update description if provided
            if description is not None:
                role.description = description
            
            # Save the updated role
            role.save()
            
            # Log the role update
            AuditService.record_data_modification(
                user=updated_by,
                action='role_update',
                resource_type='role',
                resource_id=str(role.id),
                details={"updated_fields": list(role_data.keys())}
            )
            
            return True, role
            
        except Exception as e:
            logger.error(f"Role update error: {str(e)}", exc_info=True)
            return False, _("An error occurred while updating the role. Please try again.")
    
    @classmethod
    @transaction.atomic
    def delete_role(cls, role_id: int, deleted_by: User) -> Tuple[bool, str]:
        """
        Delete a role.
        
        Args:
            role_id: ID of the role to delete
            deleted_by: User deleting the role
            
        Returns:
            Tuple containing:
                - Success flag (True if role deletion successful)
                - Success/error message
        """
        try:
            # Check if role exists
            try:
                role = Role.objects.get(id=role_id)
            except Role.DoesNotExist:
                return False, _("Role not found.")
            
            # Only superadmins can delete roles
            if not deleted_by.is_superuser:
                return False, _("Only superadmins can delete roles.")
            
            # Check if role has users
            users_count = User.objects.filter(role=role).count()
            if users_count > 0:
                return False, _("Cannot delete role with active users. Reassign users to another role first.")
            
            # Save role name for logging
            role_name = role.name
            
            # Delete the role
            role.delete()
            
            # Log the role deletion
            AuditService.record_data_modification(
                user=deleted_by,
                action='role_deletion',
                resource_type='role',
                resource_id=str(role_id),
                details={"name": role_name}
            )
            
            return True, _("Role deleted successfully.")
            
        except Exception as e:
            logger.error(f"Role deletion error: {str(e)}", exc_info=True)
            return False, _("An error occurred while deleting the role. Please try again.")
    
    @classmethod
    @transaction.atomic
    def assign_role_to_user(cls, user_id: int, role_id: int, assigned_by: User) -> Tuple[bool, str]:
        """
        Assign a role to a user.
        
        Args:
            user_id: ID of the user to assign role to
            role_id: ID of the role to assign
            assigned_by: User assigning the role
            
        Returns:
            Tuple containing:
                - Success flag (True if role assignment successful)
                - Success/error message
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Check if role exists
            try:
                role = Role.objects.get(id=role_id)
            except Role.DoesNotExist:
                return False, _("Role not found.")
            
            # Check if assigning user has permission
            if not assigned_by.is_superuser and not (assigned_by.role and assigned_by.role.is_admin_role()):
                return False, _("You don't have permission to assign roles.")
            
            # Only superadmins can assign admin roles
            if role.is_admin_role() and not assigned_by.is_superuser:
                return False, _("Only superadmins can assign admin roles.")
            
            # Save previous role for logging
            previous_role = user.role.name if user.role else None
            
            # Assign the role
            user.role = role
            user.save(update_fields=['role'])
            
            # Log the role assignment
            AuditService.record_data_modification(
                user=assigned_by,
                action='role_assignment',
                resource_type='user',
                resource_id=str(user.id),
                details={
                    "role": role.name,
                    "previous_role": previous_role
                }
            )
            
            return True, _("Role assigned successfully.")
            
        except Exception as e:
            logger.error(f"Role assignment error: {str(e)}", exc_info=True)
            return False, _("An error occurred while assigning the role. Please try again.")
    
    @classmethod
    def get_all_roles(cls) -> List[Role]:
        """
        Get all roles.
        
        Returns:
            List of all roles
        """
        return Role.objects.all().order_by('name')
    
    @classmethod
    def get_role_by_id(cls, role_id: int) -> Optional[Role]:
        """
        Get a role by ID.
        
        Args:
            role_id: ID of the role to retrieve
            
        Returns:
            Role object if found, None otherwise
        """
        try:
            return Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return None
    
    @classmethod
    def get_role_by_name(cls, name: str) -> Optional[Role]:
        """
        Get a role by name.
        
        Args:
            name: Name of the role to retrieve
            
        Returns:
            Role object if found, None otherwise
        """
        try:
            return Role.objects.get(name=name)
        except Role.DoesNotExist:
            return None
    
    @classmethod
    def ensure_default_roles_exist(cls) -> None:
        """
        Ensure that the default roles exist.
        
        Creates default roles if they don't exist.
        """
        Role.create_default_roles()
    
    @classmethod
    def get_users_by_role(cls, role_id: int) -> List[User]:
        """
        Get all users with a specific role.
        
        Args:
            role_id: ID of the role to get users for
            
        Returns:
            List of users with the role
        """
        try:
            role = Role.objects.get(id=role_id)
            return User.objects.filter(role=role).order_by('email')
        except Role.DoesNotExist:
            return []
