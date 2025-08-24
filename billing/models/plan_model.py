"""
Plan Model for Captive Portal.

This module defines the Plan model for subscription plans.

TODO:
- Implement Plan model with required fields
- Add plan validation
- Implement plan comparison methods
- Add plan pricing tiers
"""

"""
Plan Model for Captive Portal.

This module defines the Plan model for subscription plans.
"""

from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class Plan(models.Model):
    """
    Plan model for subscription plans.
    
    Defines the available subscription plans and their features.
    """
    
    name = models.CharField(
        _('name'),
        max_length=100,
        unique=True,
        help_text=_('The name of the subscription plan')
    )
    price = models.DecimalField(
        _('price'),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text=_('The price of the subscription plan')
    )
    duration_days = models.PositiveIntegerField(
        _('duration in days'),
        validators=[MinValueValidator(1)],
        help_text=_('The duration of the subscription plan in days')
    )
    max_devices = models.PositiveIntegerField(
        _('maximum devices'),
        validators=[MinValueValidator(1)],
        help_text=_('The maximum number of devices allowed for this plan')
    )
    quota_data_mb = models.PositiveIntegerField(
        _('data quota in MB'),
        validators=[MinValueValidator(1)],
        help_text=_('The data quota in megabytes for this plan')
    )
    description = models.TextField(
        _('description'),
        blank=True,
        help_text=_('A detailed description of the plan')
    )
    is_active = models.BooleanField(
        _('active'),
        default=True,
        help_text=_('Whether this plan is available for purchase')
    )
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )
    
    class Meta:
        """Meta options for the Plan model."""
        db_table = 'plans'
        verbose_name = _('plan')
        verbose_name_plural = _('plans')
        ordering = ['price']
        indexes = [
            models.Index(fields=['name'], name='plan_name_idx'),
            models.Index(fields=['price'], name='plan_price_idx'),
            models.Index(fields=['is_active'], name='plan_active_idx'),
        ]
    
    def __str__(self):
        """Return string representation of the plan."""
        return f"{self.name} - {self.price}"
    
    def daily_cost(self):
        """Calculate the daily cost of the plan."""
        if self.duration_days <= 0:
            return 0
        return float(self.price) / self.duration_days
    
    def monthly_data_quota(self):
        """Calculate the monthly data quota in GB."""
        if self.duration_days <= 0:
            return 0
        # Convert MB to GB and calculate monthly quota
        monthly_days = 30  # Approximate days in a month
        daily_quota_mb = self.quota_data_mb / self.duration_days
        monthly_quota_mb = daily_quota_mb * monthly_days
        monthly_quota_gb = monthly_quota_mb / 1024  # Convert MB to GB
        return monthly_quota_gb
    
    def is_available(self):
        """Check if the plan is available for purchase."""
        return self.is_active
    
    def get_formatted_price(self):
        """Return the formatted price of the plan."""
        return f"${self.price}"
    
    def get_formatted_duration(self):
        """Return the formatted duration of the plan."""
        if self.duration_days == 1:
            return _("1 day")
        elif self.duration_days < 30:
            return _("%(days)d days") % {'days': self.duration_days}
        elif self.duration_days == 30:
            return _("1 month")
        elif self.duration_days < 365:
            months = self.duration_days // 30
            return _("%(months)d months") % {'months': months}
        elif self.duration_days == 365:
            return _("1 year")
        else:
            years = self.duration_days // 365
            return _("%(years)d years") % {'years': years}
