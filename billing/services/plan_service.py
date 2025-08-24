"""
Plan Service for Captive Portal.

This module provides services for plan management.

TODO:
- Implement plan creation and management
- Add plan validation
- Implement plan comparison
- Add plan availability checks
"""

"""
Plan Service for Captive Portal.

This module provides services for subscription plan management, including
plan creation, modification, and retrieval. It handles the management of
available plans and their features.
"""

import logging
from typing import Dict, Tuple, Optional, Union, List, Any

from django.db import transaction
from django.utils.translation import gettext_lazy as _

from billing.models import Plan
from accounts.models import User
from audit.services.audit_service import AuditService

logger = logging.getLogger('captive_portal')


class PlanService:
    """
    Service for subscription plan management.
    
    This service handles all plan-related functionality including
    plan creation, modification, and retrieval. It ensures that
    plans are properly managed and available for subscriptions.
    """
    
    @classmethod
    @transaction.atomic
    def create_plan(cls, plan_data: Dict[str, Any], created_by: User,
                   ip_address: Optional[str] = None) -> Tuple[bool, Union[Plan, str]]:
        """
        Create a new subscription plan.
        
        Args:
            plan_data: Dictionary containing plan data
            created_by: User creating the plan
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if plan creation successful)
                - Plan object if successful, error message if failed
        """
        try:
            # Check permissions
            is_admin = created_by.is_superuser or (created_by.role and created_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can create plans.")
            
            # Validate required fields
            name = plan_data.get('name', '').strip()
            price = plan_data.get('price')
            duration_days = plan_data.get('duration_days')
            max_devices = plan_data.get('max_devices')
            quota_data_mb = plan_data.get('quota_data_mb')
            
            if not name:
                return False, _("Plan name is required.")
                
            if price is None or price < 0:
                return False, _("Plan price must be a non-negative number.")
                
            if not duration_days or duration_days <= 0:
                return False, _("Plan duration must be a positive number of days.")
                
            if not max_devices or max_devices <= 0:
                return False, _("Maximum devices must be a positive number.")
                
            if not quota_data_mb or quota_data_mb <= 0:
                return False, _("Data quota must be a positive number of megabytes.")
            
            # Check if plan name already exists
            if Plan.objects.filter(name=name).exists():
                return False, _("A plan with this name already exists.")
            
            # Create the plan
            plan = Plan.objects.create(
                name=name,
                price=price,
                duration_days=duration_days,
                max_devices=max_devices,
                quota_data_mb=quota_data_mb,
                description=plan_data.get('description', ''),
                is_active=plan_data.get('is_active', True)
            )
            
            # Log the plan creation
            AuditService.record_data_modification(
                user=created_by,
                action='plan_creation',
                resource_type='plan',
                resource_id=str(plan.id),
                ip_address=ip_address,
                details={
                    "name": name,
                    "price": str(price),
                    "duration_days": duration_days,
                    "is_active": plan.is_active
                }
            )
            
            return True, plan
            
        except Exception as e:
            logger.error(f"Plan creation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while creating the plan. Please try again.")
    
    @classmethod
    @transaction.atomic
    def update_plan(cls, plan_id: int, plan_data: Dict[str, Any], updated_by: User,
                   ip_address: Optional[str] = None) -> Tuple[bool, Union[Plan, str]]:
        """
        Update an existing subscription plan.
        
        Args:
            plan_id: ID of the plan to update
            plan_data: Dictionary containing updated plan data
            updated_by: User updating the plan
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if plan update successful)
                - Plan object if successful, error message if failed
        """
        try:
            # Check permissions
            is_admin = updated_by.is_superuser or (updated_by.role and updated_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can update plans.")
            
            # Check if plan exists
            try:
                plan = Plan.objects.get(id=plan_id)
            except Plan.DoesNotExist:
                return False, _("Plan not found.")
            
            # Validate fields if provided
            if 'name' in plan_data:
                name = plan_data.get('name', '').strip()
                if not name:
                    return False, _("Plan name cannot be empty.")
                    
                # Check if new name already exists (excluding this plan)
                if name != plan.name and Plan.objects.filter(name=name).exists():
                    return False, _("A plan with this name already exists.")
                    
                plan.name = name
            
            if 'price' in plan_data:
                price = plan_data.get('price')
                if price is None or price < 0:
                    return False, _("Plan price must be a non-negative number.")
                    
                plan.price = price
            
            if 'duration_days' in plan_data:
                duration_days = plan_data.get('duration_days')
                if not duration_days or duration_days <= 0:
                    return False, _("Plan duration must be a positive number of days.")
                    
                plan.duration_days = duration_days
            
            if 'max_devices' in plan_data:
                max_devices = plan_data.get('max_devices')
                if not max_devices or max_devices <= 0:
                    return False, _("Maximum devices must be a positive number.")
                    
                plan.max_devices = max_devices
            
            if 'quota_data_mb' in plan_data:
                quota_data_mb = plan_data.get('quota_data_mb')
                if not quota_data_mb or quota_data_mb <= 0:
                    return False, _("Data quota must be a positive number of megabytes.")
                    
                plan.quota_data_mb = quota_data_mb
            
            if 'description' in plan_data:
                plan.description = plan_data.get('description', '')
            
            if 'is_active' in plan_data:
                plan.is_active = plan_data.get('is_active')
            
            # Save the updated plan
            plan.save()
            
            # Log the plan update
            AuditService.record_data_modification(
                user=updated_by,
                action='plan_update',
                resource_type='plan',
                resource_id=str(plan.id),
                ip_address=ip_address,
                details={"updated_fields": list(plan_data.keys())}
            )
            
            return True, plan
            
        except Exception as e:
            logger.error(f"Plan update error: {str(e)}", exc_info=True)
            return False, _("An error occurred while updating the plan. Please try again.")
    
    @classmethod
    @transaction.atomic
    def toggle_plan_active_status(cls, plan_id: int, toggled_by: User,
                                 ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Toggle a plan's active status.
        
        Args:
            plan_id: ID of the plan to toggle
            toggled_by: User toggling the plan status
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if toggle successful)
                - Success/error message
        """
        try:
            # Check permissions
            is_admin = toggled_by.is_superuser or (toggled_by.role and toggled_by.role.is_admin_role())
            if not is_admin:
                return False, _("Only administrators can toggle plan status.")
            
            # Check if plan exists
            try:
                plan = Plan.objects.get(id=plan_id)
            except Plan.DoesNotExist:
                return False, _("Plan not found.")
            
            # Toggle active status
            plan.is_active = not plan.is_active
            plan.save(update_fields=['is_active'])
            
            # Log the status toggle
            AuditService.record_data_modification(
                user=toggled_by,
                action='plan_status_toggle',
                resource_type='plan',
                resource_id=str(plan.id),
                ip_address=ip_address,
                details={"is_active": plan.is_active}
            )
            
            if plan.is_active:
                return True, _("Plan activated successfully.")
            else:
                return True, _("Plan deactivated successfully.")
            
        except Exception as e:
            logger.error(f"Plan status toggle error: {str(e)}", exc_info=True)
            return False, _("An error occurred while toggling the plan status. Please try again.")
    
    @classmethod
    def get_active_plans(cls) -> List[Plan]:
        """
        Get all active plans.
        
        Returns:
            List of active plans
        """
        return Plan.objects.filter(is_active=True).order_by('price')
    
    @classmethod
    def get_all_plans(cls) -> List[Plan]:
        """
        Get all plans (both active and inactive).
        
        Returns:
            List of all plans
        """
        return Plan.objects.all().order_by('price')
    
    @classmethod
    def get_plan_by_id(cls, plan_id: int) -> Optional[Plan]:
        """
        Get a plan by ID.
        
        Args:
            plan_id: ID of the plan to retrieve
            
        Returns:
            Plan object if found, None otherwise
        """
        try:
            return Plan.objects.get(id=plan_id)
        except Plan.DoesNotExist:
            return None
    
    @classmethod
    def get_plan_by_name(cls, name: str) -> Optional[Plan]:
        """
        Get a plan by name.
        
        Args:
            name: Name of the plan to retrieve
            
        Returns:
            Plan object if found, None otherwise
        """
        try:
            return Plan.objects.get(name=name)
        except Plan.DoesNotExist:
            return None
    
    @classmethod
    def get_plans_comparison(cls) -> Dict[str, Any]:
        """
        Get a comparison of all active plans.
        
        Returns:
            Dictionary containing plan comparison data
        """
        active_plans = cls.get_active_plans()
        
        features = [
            'duration_days',
            'max_devices',
            'quota_data_mb',
            'price'
        ]
        
        plans_data = []
        for plan in active_plans:
            plan_data = {
                'id': plan.id,
                'name': plan.name,
                'description': plan.description,
                'features': {
                    'duration_days': plan.duration_days,
                    'max_devices': plan.max_devices,
                    'quota_data_mb': plan.quota_data_mb,
                    'quota_data_gb': round(plan.quota_data_mb / 1024, 2),
                    'price': str(plan.price),
                    'daily_cost': round(plan.daily_cost(), 2),
                    'formatted_duration': plan.get_formatted_duration(),
                    'formatted_price': plan.get_formatted_price()
                }
            }
            plans_data.append(plan_data)
        
        return {
            'plans': plans_data,
            'features': features
        }
