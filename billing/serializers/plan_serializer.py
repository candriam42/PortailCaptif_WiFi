"""
Plan Serializer for Captive Portal.

This module defines serializers for the Plan model.

TODO:
- Implement PlanSerializer for full model
- Add PlanCreateSerializer for plan creation
- Implement PlanUpdateSerializer for plan updates
- Add field validation
"""

"""
Plan Serializer for Captive Portal.

This module defines serializers for the Plan model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from billing.models import Plan


class PlanSerializer(serializers.ModelSerializer):
    """
    Serializer for Plan model.
    
    This serializer is used for plan management operations.
    
    Permissions:
    - Read: Any authenticated user can read plans
    - Write: Only admin users can create/update/delete plans
    """
    
    formatted_price = serializers.SerializerMethodField()
    formatted_duration = serializers.SerializerMethodField()
    monthly_data_quota_gb = serializers.SerializerMethodField()
    daily_cost = serializers.SerializerMethodField()
    
    def get_formatted_price(self, obj):
        """Get the formatted price of the plan."""
        return obj.get_formatted_price()
    
    def get_formatted_duration(self, obj):
        """Get the formatted duration of the plan."""
        return obj.get_formatted_duration()
    
    def get_monthly_data_quota_gb(self, obj):
        """Get the monthly data quota in GB."""
        return round(obj.monthly_data_quota(), 2)
    
    def get_daily_cost(self, obj):
        """Get the daily cost of the plan."""
        return round(obj.daily_cost(), 2)
    
    class Meta:
        model = Plan
        fields = [
            'id', 'name', 'description', 'price', 'formatted_price',
            'duration_days', 'formatted_duration', 'max_devices',
            'quota_data_mb', 'monthly_data_quota_gb', 'daily_cost',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'formatted_price', 'formatted_duration',
            'monthly_data_quota_gb', 'daily_cost',
            'created_at', 'updated_at'
        ]
    
    def validate_price(self, value):
        """
        Validate plan price.
        
        Args:
            value: Price to validate
            
        Returns:
            Decimal: Validated price
            
        Raises:
            serializers.ValidationError: If price is negative
        """
        if value < 0:
            raise serializers.ValidationError(_("Price cannot be negative."))
        return value
    
    def validate_duration_days(self, value):
        """
        Validate plan duration.
        
        Args:
            value: Duration in days to validate
            
        Returns:
            int: Validated duration
            
        Raises:
            serializers.ValidationError: If duration is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Duration must be a positive number of days."))
        return value
    
    def validate_max_devices(self, value):
        """
        Validate maximum devices.
        
        Args:
            value: Maximum devices to validate
            
        Returns:
            int: Validated maximum devices
            
        Raises:
            serializers.ValidationError: If max_devices is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Maximum devices must be a positive number."))
        return value
    
    def validate_quota_data_mb(self, value):
        """
        Validate data quota.
        
        Args:
            value: Data quota in MB to validate
            
        Returns:
            int: Validated data quota
            
        Raises:
            serializers.ValidationError: If quota is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Data quota must be a positive number of megabytes."))
        return value
    
    def validate_name(self, value):
        """
        Validate plan name.
        
        Args:
            value: Name to validate
            
        Returns:
            str: Validated name
            
        Raises:
            serializers.ValidationError: If name is already in use
        """
        # Check if name is being updated and is different
        if self.instance and self.instance.name == value:
            return value
            
        # Check if name is already in use
        if Plan.objects.filter(name=value).exists():
            raise serializers.ValidationError(_("A plan with this name already exists."))
        
        return value


class PlanListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for listing plans.
    
    This serializer is used for displaying plan lists for users to choose from.
    
    Permissions:
    - Read: Any authenticated user can list active plans
    """
    
    formatted_price = serializers.SerializerMethodField()
    formatted_duration = serializers.SerializerMethodField()
    
    def get_formatted_price(self, obj):
        """Get the formatted price of the plan."""
        return obj.get_formatted_price()
    
    def get_formatted_duration(self, obj):
        """Get the formatted duration of the plan."""
        return obj.get_formatted_duration()
    
    class Meta:
        model = Plan
        fields = [
            'id', 'name', 'price', 'formatted_price',
            'duration_days', 'formatted_duration',
            'max_devices', 'quota_data_mb'
        ]
        read_only_fields = fields


class PublicPlanSerializer(serializers.ModelSerializer):
    """
    Serializer for public display of plans.
    
    This serializer is used for public display of plans to unauthenticated users.
    
    Permissions:
    - Read: Any user (even unauthenticated) can view public plan information
    """
    
    formatted_price = serializers.SerializerMethodField()
    formatted_duration = serializers.SerializerMethodField()
    data_quota_gb = serializers.SerializerMethodField()
    
    def get_formatted_price(self, obj):
        """Get the formatted price of the plan."""
        return obj.get_formatted_price()
    
    def get_formatted_duration(self, obj):
        """Get the formatted duration of the plan."""
        return obj.get_formatted_duration()
    
    def get_data_quota_gb(self, obj):
        """Get the data quota in GB."""
        return round(obj.quota_data_mb / 1024, 2)
    
    class Meta:
        model = Plan
        fields = [
            'id', 'name', 'description', 'price', 'formatted_price',
            'duration_days', 'formatted_duration', 'max_devices',
            'quota_data_mb', 'data_quota_gb'
        ]
        read_only_fields = fields
