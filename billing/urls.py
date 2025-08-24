"""
URL patterns for the Billing app.

This module defines the URL routing for all billing-related endpoints.

TODO:
- Add URL patterns for subscription management
- Add URL patterns for plan management
- Add URL patterns for payment processing
"""

from django.urls import path

from billing.views import subscription_view, plan_view, payment_view

urlpatterns = [
    # TODO: Add URL patterns for the billing app
]