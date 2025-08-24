"""
Subscription Service for Captive Portal.

This module provides services for subscription management.

TODO:
- Implement subscription creation and management
- Add subscription validation
- Implement subscription renewal and cancellation
- Add subscription status updates
"""

"""
Subscription Service for Captive Portal.

This module provides services for subscription management, including
subscription creation, renewal, cancellation, and validation.
"""

import logging
from datetime import timedelta
from typing import Dict, Tuple, Optional, Union, List, Any

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from billing.models import Subscription, Plan
from accounts.models import User
from audit.services.audit_service import AuditService
from notifications.services.email_notification_service import EmailNotificationService

logger = logging.getLogger('captive_portal')


class SubscriptionService:
    """
    Service for subscription management.
    
    This service handles all subscription-related functionality including
    subscription creation, renewal, cancellation, and validation. It ensures
    that subscriptions are properly managed and users have the appropriate
    access based on their subscription status.
    """
    
    @classmethod
    @transaction.atomic
    def create_subscription(cls, user_id: int, plan_id: int, start_date: Optional[timezone.datetime] = None,
                           auto_renew: bool = False, created_by: User = None,
                           ip_address: Optional[str] = None) -> Tuple[bool, Union[Subscription, str]]:
        """
        Create a new subscription.
        
        Args:
            user_id: ID of the user to create subscription for
            plan_id: ID of the plan to subscribe to
            start_date: Optional start date for the subscription (defaults to now)
            auto_renew: Whether the subscription should auto-renew
            created_by: User creating the subscription (for admin-created subscriptions)
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if subscription creation successful)
                - Subscription object if successful, error message if failed
        """
        try:
            # Check if user exists
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return False, _("User not found.")
            
            # Check if plan exists
            try:
                plan = Plan.objects.get(id=plan_id)
            except Plan.DoesNotExist:
                return False, _("Plan not found.")
            
            # Check if plan is active
            if not plan.is_active:
                return False, _("The selected plan is not available.")
            
            # Check if user already has an active subscription
            active_subscription = Subscription.objects.filter(
                user=user,
                is_active=True,
                status__in=[Subscription.STATUS_ACTIVE, Subscription.STATUS_PENDING]
            ).first()
            
            if active_subscription:
                return False, _("User already has an active subscription. Please cancel it before creating a new one.")
            
            # Set default start date if not provided
            if not start_date:
                start_date = timezone.now()
            
            # Calculate end date based on plan duration
            end_date = start_date + timedelta(days=plan.duration_days)
            
            # Determine initial status
            status = Subscription.STATUS_PENDING if start_date > timezone.now() else Subscription.STATUS_ACTIVE
            
            # Create the subscription
            subscription = Subscription.objects.create(
                user=user,
                plan=plan,
                start_date=start_date,
                end_date=end_date,
                is_active=True,
                status=status,
                auto_renew=auto_renew
            )
            
            # Log the subscription creation
            actor = created_by if created_by else user
            AuditService.record_data_modification(
                user=actor,
                action='subscription_creation',
                resource_type='subscription',
                resource_id=str(subscription.id),
                ip_address=ip_address,
                details={
                    "plan": plan.name,
                    "amount": str(plan.price),
                    "duration_days": plan.duration_days,
                    "auto_renew": auto_renew
                }
            )
            
            # Send subscription confirmation email
            EmailNotificationService.send_subscription_confirmation(
                user=user,
                subscription=subscription
            )
            
            return True, subscription
            
        except Exception as e:
            logger.error(f"Subscription creation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while creating the subscription. Please try again.")
    
    @classmethod
    @transaction.atomic
    def renew_subscription(cls, subscription_id: int, renewed_by: User,
                          ip_address: Optional[str] = None) -> Tuple[bool, Union[Subscription, str]]:
        """
        Renew an existing subscription.
        
        Args:
            subscription_id: ID of the subscription to renew
            renewed_by: User renewing the subscription
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if renewal successful)
                - Subscription object if successful, error message if failed
        """
        try:
            # Check if subscription exists
            try:
                subscription = Subscription.objects.get(id=subscription_id)
            except Subscription.DoesNotExist:
                return False, _("Subscription not found.")
            
            # Check permissions
            is_admin = renewed_by.is_superuser or (renewed_by.role and renewed_by.role.is_admin_role())
            if subscription.user.id != renewed_by.id and not is_admin:
                return False, _("You don't have permission to renew this subscription.")
            
            # Check if subscription is cancelled
            if subscription.status == Subscription.STATUS_CANCELLED:
                return False, _("Cannot renew a cancelled subscription. Please create a new subscription.")
            
            # Check if plan is still active
            if not subscription.plan.is_active:
                return False, _("The subscription plan is no longer available.")
            
            # Determine the start date for renewal
            now = timezone.now()
            
            # If subscription is still active, extend from end date
            if subscription.end_date > now and subscription.status == Subscription.STATUS_ACTIVE:
                new_start_date = subscription.end_date
            else:
                # If expired or inactive, start from now
                new_start_date = now
                
            # Calculate new end date
            new_end_date = new_start_date + timedelta(days=subscription.plan.duration_days)
            
            # Update the subscription
            subscription.start_date = new_start_date
            subscription.end_date = new_end_date
            subscription.is_active = True
            subscription.status = Subscription.STATUS_ACTIVE
            subscription.save()
            
            # Log the subscription renewal
            AuditService.record_data_modification(
                user=renewed_by,
                action='subscription_renewal',
                resource_type='subscription',
                resource_id=str(subscription.id),
                ip_address=ip_address,
                details={
                    "plan": subscription.plan.name,
                    "amount": str(subscription.plan.price),
                    "new_end_date": new_end_date.isoformat()
                }
            )
            
            # Send renewal confirmation email
            EmailNotificationService.send_subscription_renewal_confirmation(
                user=subscription.user,
                subscription=subscription
            )
            
            return True, subscription
            
        except Exception as e:
            logger.error(f"Subscription renewal error: {str(e)}", exc_info=True)
            return False, _("An error occurred while renewing the subscription. Please try again.")
    
    @classmethod
    @transaction.atomic
    def cancel_subscription(cls, subscription_id: int, cancelled_by: User,
                           ip_address: Optional[str] = None) -> Tuple[bool, str]:
        """
        Cancel an existing subscription.
        
        Args:
            subscription_id: ID of the subscription to cancel
            cancelled_by: User cancelling the subscription
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if cancellation successful)
                - Success/error message
        """
        try:
            # Check if subscription exists
            try:
                subscription = Subscription.objects.get(id=subscription_id)
            except Subscription.DoesNotExist:
                return False, _("Subscription not found.")
            
            # Check permissions
            is_admin = cancelled_by.is_superuser or (cancelled_by.role and cancelled_by.role.is_admin_role())
            if subscription.user.id != cancelled_by.id and not is_admin:
                return False, _("You don't have permission to cancel this subscription.")
            
            # Check if subscription is already cancelled
            if subscription.status == Subscription.STATUS_CANCELLED:
                return False, _("This subscription is already cancelled.")
            
            # Cancel the subscription
            subscription.is_active = False
            subscription.status = Subscription.STATUS_CANCELLED
            subscription.auto_renew = False
            subscription.save()
            
            # Log the subscription cancellation
            AuditService.record_data_modification(
                user=cancelled_by,
                action='subscription_cancellation',
                resource_type='subscription',
                resource_id=str(subscription.id),
                ip_address=ip_address,
                details={
                    "plan": subscription.plan.name,
                    "was_active": subscription.status == Subscription.STATUS_ACTIVE
                }
            )
            
            # Send cancellation confirmation email
            EmailNotificationService.send_subscription_cancellation(
                user=subscription.user,
                subscription=subscription
            )
            
            return True, _("Subscription cancelled successfully.")
            
        except Exception as e:
            logger.error(f"Subscription cancellation error: {str(e)}", exc_info=True)
            return False, _("An error occurred while cancelling the subscription. Please try again.")
    
    @classmethod
    @transaction.atomic
    def change_subscription_plan(cls, subscription_id: int, new_plan_id: int, changed_by: User,
                                ip_address: Optional[str] = None) -> Tuple[bool, Union[Subscription, str]]:
        """
        Change the plan of an existing subscription.
        
        Args:
            subscription_id: ID of the subscription to change
            new_plan_id: ID of the new plan
            changed_by: User changing the subscription
            ip_address: IP address of the request (for audit logging)
            
        Returns:
            Tuple containing:
                - Success flag (True if plan change successful)
                - Subscription object if successful, error message if failed
        """
        try:
            # Check if subscription exists
            try:
                subscription = Subscription.objects.get(id=subscription_id)
            except Subscription.DoesNotExist:
                return False, _("Subscription not found.")
            
            # Check if new plan exists
            try:
                new_plan = Plan.objects.get(id=new_plan_id)
            except Plan.DoesNotExist:
                return False, _("Plan not found.")
            
            # Check if new plan is active
            if not new_plan.is_active:
                return False, _("The selected plan is not available.")
            
            # Check permissions
            is_admin = changed_by.is_superuser or (changed_by.role and changed_by.role.is_admin_role())
            if subscription.user.id != changed_by.id and not is_admin:
                return False, _("You don't have permission to change this subscription.")
            
            # Check if subscription is active
            if not subscription.is_active or subscription.status != Subscription.STATUS_ACTIVE:
                return False, _("Cannot change plan of an inactive subscription.")
            
            # Save old plan for logging
            old_plan = subscription.plan
            
            # Calculate new end date based on time remaining and new plan duration
            now = timezone.now()
            remaining_seconds = (subscription.end_date - now).total_seconds()
            remaining_percentage = remaining_seconds / (subscription.plan.duration_days * 86400)
            
            new_duration_seconds = new_plan.duration_days * 86400 * remaining_percentage
            new_end_date = now + timedelta(seconds=new_duration_seconds)
            
            # Update the subscription
            subscription.plan = new_plan
            subscription.end_date = new_end_date
            subscription.save()
            
            # Log the subscription plan change
            AuditService.record_data_modification(
                user=changed_by,
                action='subscription_plan_change',
                resource_type='subscription',
                resource_id=str(subscription.id),
                ip_address=ip_address,
                details={
                    "old_plan": old_plan.name,
                    "new_plan": new_plan.name,
                    "old_end_date": subscription.end_date.isoformat(),
                    "new_end_date": new_end_date.isoformat()
                }
            )
            
            # Send plan change confirmation email
            EmailNotificationService.send_subscription_plan_change(
                user=subscription.user,
                subscription=subscription,
                old_plan_name=old_plan.name
            )
            
            return True, subscription
            
        except Exception as e:
            logger.error(f"Subscription plan change error: {str(e)}", exc_info=True)
            return False, _("An error occurred while changing the subscription plan. Please try again.")
    
    @classmethod
    def get_active_subscription(cls, user_id: int) -> Optional[Subscription]:
        """
        Get the active subscription for a user.
        
        Args:
            user_id: ID of the user to get subscription for
            
        Returns:
            Active subscription if found, None otherwise
        """
        try:
            return Subscription.objects.filter(
                user_id=user_id,
                is_active=True,
                status=Subscription.STATUS_ACTIVE
            ).select_related('plan').first()
        except Exception as e:
            logger.error(f"Error getting active subscription: {str(e)}", exc_info=True)
            return None
    
    @classmethod
    def get_user_subscriptions(cls, user_id: int) -> List[Subscription]:
        """
        Get all subscriptions for a user.
        
        Args:
            user_id: ID of the user to get subscriptions for
            
        Returns:
            List of user's subscriptions
        """
        try:
            return Subscription.objects.filter(user_id=user_id).select_related('plan').order_by('-created_at')
        except Exception as e:
            logger.error(f"Error getting user subscriptions: {str(e)}", exc_info=True)
            return []
    
    @classmethod
    def check_subscription_status(cls, subscription_id: int) -> Dict[str, Any]:
        """
        Check the status of a subscription.
        
        Args:
            subscription_id: ID of the subscription to check
            
        Returns:
            Dictionary containing subscription status information
        """
        try:
            subscription = Subscription.objects.get(id=subscription_id)
            
            now = timezone.now()
            days_remaining = subscription.days_remaining()
            
            # Calculate usage percentage
            total_days = (subscription.end_date - subscription.start_date).days
            if total_days <= 0:
                usage_percentage = 100
            else:
                elapsed_days = (now - subscription.start_date).days
                usage_percentage = min(100, max(0, (elapsed_days / total_days) * 100))
            
            # Check if subscription is about to expire
            is_expiring_soon = days_remaining <= 7 and subscription.is_active
            
            # Update subscription status if expired
            if subscription.is_active and subscription.end_date < now:
                subscription.is_active = False
                subscription.status = Subscription.STATUS_EXPIRED
                subscription.save()
            
            return {
                'subscription_id': subscription.id,
                'plan_name': subscription.plan.name,
                'status': subscription.status,
                'is_active': subscription.is_active,
                'start_date': subscription.start_date,
                'end_date': subscription.end_date,
                'days_remaining': days_remaining,
                'usage_percentage': usage_percentage,
                'is_expiring_soon': is_expiring_soon,
                'auto_renew': subscription.auto_renew
            }
            
        except Subscription.DoesNotExist:
            return {
                'error': _("Subscription not found.")
            }
        except Exception as e:
            logger.error(f"Error checking subscription status: {str(e)}", exc_info=True)
            return {
                'error': _("An error occurred while checking the subscription status.")
            }
    
    @classmethod
    @transaction.atomic
    def toggle_auto_renew(cls, subscription_id: int, user: User) -> Tuple[bool, str]:
        """
        Toggle auto-renew setting for a subscription.
        
        Args:
            subscription_id: ID of the subscription to update
            user: User updating the subscription
            
        Returns:
            Tuple containing:
                - Success flag (True if update successful)
                - Success/error message
        """
        try:
            # Check if subscription exists
            try:
                subscription = Subscription.objects.get(id=subscription_id)
            except Subscription.DoesNotExist:
                return False, _("Subscription not found.")
            
            # Check permissions
            is_admin = user.is_superuser or (user.role and user.role.is_admin_role())
            if subscription.user.id != user.id and not is_admin:
                return False, _("You don't have permission to update this subscription.")
            
            # Check if subscription is active
            if not subscription.is_active or subscription.status not in [Subscription.STATUS_ACTIVE, Subscription.STATUS_PENDING]:
                return False, _("Cannot update auto-renew for an inactive subscription.")
            
            # Toggle auto-renew
            subscription.auto_renew = not subscription.auto_renew
            subscription.save(update_fields=['auto_renew'])
            
            # Log the auto-renew update
            AuditService.record_data_modification(
                user=user,
                action='subscription_auto_renew_update',
                resource_type='subscription',
                resource_id=str(subscription.id),
                details={"auto_renew": subscription.auto_renew}
            )
            
            # Send confirmation email
            if subscription.auto_renew:
                EmailNotificationService.send_auto_renew_enabled(
                    user=subscription.user,
                    subscription=subscription
                )
            else:
                EmailNotificationService.send_auto_renew_disabled(
                    user=subscription.user,
                    subscription=subscription
                )
            
            message = _("Auto-renew enabled.") if subscription.auto_renew else _("Auto-renew disabled.")
            return True, message
            
        except Exception as e:
            logger.error(f"Error toggling auto-renew: {str(e)}", exc_info=True)
            return False, _("An error occurred while updating auto-renew. Please try again.")
    
    @classmethod
    def process_expired_subscriptions(cls) -> int:
        """
        Process expired subscriptions.
        
        Updates the status of expired subscriptions.
        
        Returns:
            Number of subscriptions processed
        """
        try:
            now = timezone.now()
            
            # Find active subscriptions that are expired
            expired_subscriptions = Subscription.objects.filter(
                is_active=True,
                end_date__lt=now,
                status=Subscription.STATUS_ACTIVE
            )
            
            count = 0
            for subscription in expired_subscriptions:
                # Update status
                subscription.is_active = False
                subscription.status = Subscription.STATUS_EXPIRED
                subscription.save()
                
                # Send expiration notification
                EmailNotificationService.send_subscription_expired(
                    user=subscription.user,
                    subscription=subscription
                )
                
                count += 1
            
            return count
            
        except Exception as e:
            logger.error(f"Error processing expired subscriptions: {str(e)}", exc_info=True)
            return 0
    
    @classmethod
    def process_subscription_renewals(cls) -> int:
        """
        Process subscription renewals.
        
        Automatically renews subscriptions set to auto-renew.
        
        Returns:
            Number of subscriptions renewed
        """
        try:
            now = timezone.now()
            
            # Find active subscriptions with auto-renew enabled that are about to expire
            renewable_subscriptions = Subscription.objects.filter(
                is_active=True,
                status=Subscription.STATUS_ACTIVE,
                auto_renew=True,
                end_date__lt=now + timedelta(days=1)  # Will expire within 1 day
            )
            
            count = 0
            for subscription in renewable_subscriptions:
                try:
                    # Calculate new end date
                    new_end_date = subscription.end_date + timedelta(days=subscription.plan.duration_days)
                    
                    # Update subscription
                    subscription.end_date = new_end_date
                    subscription.save()
                    
                    # Log the automatic renewal
                    AuditService.record_data_modification(
                        user=None,  # System action
                        action='subscription_auto_renewal',
                        resource_type='subscription',
                        resource_id=str(subscription.id),
                        details={
                            "plan": subscription.plan.name,
                            "amount": str(subscription.plan.price),
                            "new_end_date": new_end_date.isoformat()
                        }
                    )
                    
                    # Send renewal confirmation email
                    EmailNotificationService.send_subscription_auto_renewed(
                        user=subscription.user,
                        subscription=subscription
                    )
                    
                    count += 1
                    
                except Exception as e:
                    logger.error(f"Error auto-renewing subscription {subscription.id}: {str(e)}", exc_info=True)
            
            return count
            
        except Exception as e:
            logger.error(f"Error processing subscription renewals: {str(e)}", exc_info=True)
            return 0
    
    @classmethod
    def send_expiration_reminders(cls) -> int:
        """
        Send reminders for subscriptions about to expire.
        
        Returns:
            Number of reminders sent
        """
        try:
            now = timezone.now()
            
            # Find active subscriptions that will expire in the next 3 days
            expiring_subscriptions = Subscription.objects.filter(
                is_active=True,
                status=Subscription.STATUS_ACTIVE,
                auto_renew=False,  # Only remind for non-auto-renew subscriptions
                end_date__gt=now,
                end_date__lt=now + timedelta(days=3)
            )
            
            count = 0
            for subscription in expiring_subscriptions:
                try:
                    # Calculate days until expiration
                    days_left = (subscription.end_date - now).days
                    
                    # Send reminder email
                    EmailNotificationService.send_subscription_expiry_reminder(
                        user=subscription.user,
                        subscription=subscription,
                        days_left=days_left
                    )
                    
                    count += 1
                    
                except Exception as e:
                    logger.error(f"Error sending expiration reminder for subscription {subscription.id}: {str(e)}", exc_info=True)
            
            return count
            
        except Exception as e:
            logger.error(f"Error sending expiration reminders: {str(e)}", exc_info=True)
            return 0
