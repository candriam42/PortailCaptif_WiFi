"""
Subscription Serializer for Captive Portal.

This module defines serializers for the Subscription model.

TODO:
- Implement SubscriptionSerializer for full model
- Add SubscriptionCreateSerializer for subscription creation
- Implement SubscriptionUpdateSerializer for subscription updates
- Add field validation
"""

"""
Subscription Serializer for Captive Portal.

This module defines serializers for the Subscription model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from accounts.serializers.user_serializer import UserListSerializer
from billing.models import Subscription, Plan
from billing.serializers.plan_serializer import PlanSerializer


class SubscriptionSerializer(serializers.ModelSerializer):
    """
    Serializer for Subscription model.
    
    This serializer is used for subscription management operations.
    
    Permissions:
    - Read: Users can read their own subscriptions, admins can read any subscription
    - Write: Only admin users can create/update/delete subscriptions
    """
    
    plan_details = PlanSerializer(source='plan', read_only=True)
    user_details = UserListSerializer(source='user', read_only=True)
    days_remaining = serializers.SerializerMethodField()
    usage_percentage = serializers.SerializerMethodField()
    
    def get_days_remaining(self, obj):
        """Get the number of days remaining in the subscription."""
        return obj.days_remaining()
    
    def get_usage_percentage(self, obj):
        """Get the percentage of subscription period used."""
        return round(obj.get_usage_percentage(), 2)
    
    class Meta:
        model = Subscription
        fields = [
            'id', 'user', 'user_details', 'plan', 'plan_details',
            'start_date', 'end_date', 'is_active', 'status',
            'auto_renew', 'days_remaining', 'usage_percentage',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'days_remaining', 'usage_percentage', 'created_at', 'updated_at']
    
    def validate_start_date(self, value):
        """
        Validate subscription start date.
        
        Args:
            value: Start date to validate
            
        Returns:
            datetime: Validated start date
            
        Raises:
            serializers.ValidationError: If start date is in the past (for new subscriptions)
        """
        # Only validate for new subscriptions, not updates
        if not self.instance and value < timezone.now():
            raise serializers.ValidationError(_("Start date cannot be in the past."))
        return value
    
    def validate_end_date(self, value):
        """
        Validate subscription end date.
        
        Args:
            value: End date to validate
            
        Returns:
            datetime: Validated end date
            
        Raises:
            serializers.ValidationError: If end date is before start date
        """
        # For updates, check against existing start_date if not provided in update
        if self.instance:
            start_date = self.initial_data.get('start_date', self.instance.start_date)
        else:
            start_date = self.initial_data.get('start_date')
        
        if start_date and value <= start_date:
            raise serializers.ValidationError(_("End date must be after start date."))
        
        return value
    
    def validate_user(self, value):
        """
        Validate user for the subscription.
        
        Args:
            value: User to validate
            
        Returns:
            User: Validated user
            
        Raises:
            serializers.ValidationError: If user already has an active subscription
        """
        # Only check for new subscriptions, not updates
        if not self.instance:
            # Check if user already has an active subscription
            active_subscription = Subscription.objects.filter(
                user=value,
                is_active=True,
                status=Subscription.STATUS_ACTIVE
            ).first()
            
            if active_subscription:
                raise serializers.ValidationError(
                    _("User already has an active subscription. Please cancel it before creating a new one.")
                )
        
        return value
    
    def validate_plan(self, value):
        """
        Validate plan for the subscription.
        
        Args:
            value: Plan to validate
            
        Returns:
            Plan: Validated plan
            
        Raises:
            serializers.ValidationError: If plan is not active
        """
        if not value.is_active:
            raise serializers.ValidationError(_("Cannot subscribe to an inactive plan."))
        
        return value
    
    def validate(self, data):
        """
        Validate the complete subscription data.
        
        Args:
            data: Subscription data to validate
            
        Returns:
            dict: Validated subscription data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Set end_date based on plan duration if not provided
        if 'plan' in data and 'end_date' not in data:
            plan = data['plan']
            
            if 'start_date' in data:
                start_date = data['start_date']
            elif self.instance:
                start_date = self.instance.start_date
            else:
                start_date = timezone.now()
                
            data['end_date'] = start_date + timezone.timedelta(days=plan.duration_days)
        
        # Validate status transitions
        if self.instance and 'status' in data:
            new_status = data['status']
            old_status = self.instance.status
            
            # Prevent certain status transitions
            invalid_transitions = {
                Subscription.STATUS_CANCELLED: [Subscription.STATUS_ACTIVE, Subscription.STATUS_PENDING],
                Subscription.STATUS_EXPIRED: [Subscription.STATUS_ACTIVE, Subscription.STATUS_PENDING],
            }
            
            if old_status in invalid_transitions and new_status in invalid_transitions[old_status]:
                raise serializers.ValidationError({
                    'status': _("Cannot change status from '%(old)s' to '%(new)s'") % {
                        'old': old_status,
                        'new': new_status
                    }
                })
        
        return data


class SubscriptionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating subscriptions.
    
    This serializer is used when a user subscribes to a plan.
    
    Permissions:
    - Create: Users can create subscriptions for themselves, admins can create for any user
    """
    
    class Meta:
        model = Subscription
        fields = ['user', 'plan', 'start_date', 'auto_renew']
        extra_kwargs = {
            'start_date': {'required': False, 'default': timezone.now},
            'auto_renew': {'required': False, 'default': False},
        }
    
    def validate(self, data):
        """
        Validate the subscription creation data.
        
        Args:
            data: Subscription creation data to validate
            
        Returns:
            dict: Validated subscription creation data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Set default start date if not provided
        if 'start_date' not in data:
            data['start_date'] = timezone.now()
        
        # Check if user already has an active subscription
        user = data['user']
        active_subscription = Subscription.objects.filter(
            user=user,
            is_active=True,
            status=Subscription.STATUS_ACTIVE
        ).first()
        
        if active_subscription:
            raise serializers.ValidationError(
                _("User already has an active subscription. Please cancel it before creating a new one.")
            )
        
        # Check if plan is active
        plan = data['plan']
        if not plan.is_active:
            raise serializers.ValidationError(_("Cannot subscribe to an inactive plan."))
        
        # Set end date based on plan duration
        data['end_date'] = data['start_date'] + timezone.timedelta(days=plan.duration_days)
        
        # Set default status
        if data['start_date'] > timezone.now():
            data['status'] = Subscription.STATUS_PENDING
        else:
            data['status'] = Subscription.STATUS_ACTIVE
        
        # Set active flag
        data['is_active'] = True
        
        return data


class SubscriptionUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating subscriptions.
    
    This serializer is used for subscription updates such as cancellation or renewal.
    
    Permissions:
    - Update: Users can update their own subscriptions, admins can update any subscription
    """
    
    class Meta:
        model = Subscription
        fields = ['is_active', 'status', 'auto_renew', 'end_date']
    
    def validate(self, data):
        """
        Validate the subscription update data.
        
        Args:
            data: Subscription update data to validate
            
        Returns:
            dict: Validated subscription update data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Validate status transitions
        if 'status' in data:
            new_status = data['status']
            old_status = self.instance.status
            
            # Prevent certain status transitions
            invalid_transitions = {
                Subscription.STATUS_CANCELLED: [Subscription.STATUS_ACTIVE, Subscription.STATUS_PENDING],
                Subscription.STATUS_EXPIRED: [Subscription.STATUS_ACTIVE, Subscription.STATUS_PENDING],
            }
            
            if old_status in invalid_transitions and new_status in invalid_transitions[old_status]:
                raise serializers.ValidationError({
                    'status': _("Cannot change status from '%(old)s' to '%(new)s'") % {
                        'old': old_status,
                        'new': new_status
                    }
                })
        
        # If cancelling subscription, set status to cancelled
        if 'is_active' in data and not data['is_active'] and self.instance.is_active:
            data['status'] = Subscription.STATUS_CANCELLED
        
        # If setting to active, validate that it's not expired
        if 'is_active' in data and data['is_active'] and not self.instance.is_active:
            if self.instance.end_date < timezone.now():
                raise serializers.ValidationError({
                    'is_active': _("Cannot activate an expired subscription. Please create a new subscription.")
                })
        
        # Validate end_date if provided
        if 'end_date' in data:
            if data['end_date'] <= self.instance.start_date:
                raise serializers.ValidationError({
                    'end_date': _("End date must be after start date.")
                })
        
        return data


class UserSubscriptionSerializer(serializers.ModelSerializer):
    """
    Serializer for displaying a user's subscription details.
    
    This serializer is used for users to view their own subscription details.
    
    Permissions:
    - Read: Users can read their own subscription details
    """
    
    plan_details = PlanSerializer(source='plan', read_only=True)
    days_remaining = serializers.SerializerMethodField()
    usage_percentage = serializers.SerializerMethodField()
    
    def get_days_remaining(self, obj):
        """Get the number of days remaining in the subscription."""
        return obj.days_remaining()
    
    def get_usage_percentage(self, obj):
        """Get the percentage of subscription period used."""
        return round(obj.get_usage_percentage(), 2)
    
    class Meta:
        model = Subscription
        fields = [
            'id', 'plan', 'plan_details', 'start_date', 'end_date',
            'is_active', 'status', 'auto_renew', 'days_remaining',
            'usage_percentage', 'created_at'
        ]
        read_only_fields = fields
