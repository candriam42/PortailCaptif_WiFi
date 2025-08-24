"""
Payment Serializer for Captive Portal.

This module defines serializers for the Payment model.

TODO:
- Implement PaymentSerializer for full model
- Add PaymentCreateSerializer for payment creation
- Implement PaymentUpdateSerializer for payment updates
- Add field validation
"""

"""
Payment Serializer for Captive Portal.

This module defines serializers for the Payment model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from accounts.serializers.user_serializer import UserListSerializer
from billing.models import Payment, Subscription
from billing.serializers.subscription_serializer import SubscriptionSerializer


class PaymentSerializer(serializers.ModelSerializer):
    """
    Serializer for Payment model.
    
    This serializer is used for payment management operations.
    
    Permissions:
    - Read: Users can read their own payments, admins can read any payment
    - Write: Only admin users can create/update/delete payments
    """
    
    user_details = UserListSerializer(source='user', read_only=True)
    subscription_details = SubscriptionSerializer(source='subscription', read_only=True)
    receipt = serializers.SerializerMethodField()
    
    def get_receipt(self, obj):
        """Get the receipt for the payment if available."""
        if obj.status == Payment.STATUS_COMPLETED:
            return obj.generate_receipt()
        return None
    
    class Meta:
        model = Payment
        fields = [
            'id', 'user', 'user_details', 'subscription', 'subscription_details',
            'amount', 'currency', 'payment_method', 'transaction_id',
            'status', 'refund_reason', 'payment_data', 'receipt', 'created_at'
        ]
        read_only_fields = ['id', 'transaction_id', 'receipt', 'created_at']
    
    def validate_amount(self, value):
        """
        Validate payment amount.
        
        Args:
            value: Amount to validate
            
        Returns:
            Decimal: Validated amount
            
        Raises:
            serializers.ValidationError: If amount is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Payment amount must be positive."))
        return value
    
    def validate_subscription(self, value):
        """
        Validate subscription for the payment.
        
        Args:
            value: Subscription to validate
            
        Returns:
            Subscription: Validated subscription
            
        Raises:
            serializers.ValidationError: If subscription is not for the user
        """
        if value:
            user = self.initial_data.get('user')
            if user and str(value.user.id) != str(user):
                raise serializers.ValidationError(_("Subscription must belong to the user making the payment."))
        return value
    
    def validate(self, data):
        """
        Validate the complete payment data.
        
        Args:
            data: Payment data to validate
            
        Returns:
            dict: Validated payment data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Validate status transitions for existing payments
        if self.instance and 'status' in data:
            old_status = self.instance.status
            new_status = data['status']
            
            # Define valid status transitions
            valid_transitions = {
                Payment.STATUS_PENDING: [Payment.STATUS_COMPLETED, Payment.STATUS_FAILED],
                Payment.STATUS_COMPLETED: [Payment.STATUS_REFUNDED],
                Payment.STATUS_FAILED: [Payment.STATUS_PENDING],
                Payment.STATUS_REFUNDED: [],  # No transitions from refunded
            }
            
            if new_status not in valid_transitions[old_status]:
                valid_transitions_str = ', '.join(valid_transitions[old_status])
                raise serializers.ValidationError({
                    'status': _("Invalid status transition. From '%(old)s', valid transitions are: %(valid)s") % {
                        'old': old_status,
                        'valid': valid_transitions_str or _("none")
                    }
                })
            
            # If transitioning to refunded, require refund_reason
            if new_status == Payment.STATUS_REFUNDED and not data.get('refund_reason'):
                raise serializers.ValidationError({
                    'refund_reason': _("Refund reason is required when refunding a payment.")
                })
        
        return data


class PaymentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating payments.
    
    This serializer is used when a user makes a payment for a subscription.
    
    Permissions:
    - Create: Users can create payments for themselves, admins can create for any user
    """
    
    class Meta:
        model = Payment
        fields = [
            'user', 'subscription', 'amount', 'currency', 
            'payment_method', 'payment_data'
        ]
        extra_kwargs = {
            'amount': {'required': True},
            'currency': {'required': True},
            'payment_method': {'required': True},
        }
    
    def validate_amount(self, value):
        """
        Validate payment amount.
        
        Args:
            value: Amount to validate
            
        Returns:
            Decimal: Validated amount
            
        Raises:
            serializers.ValidationError: If amount is not positive
        """
        if value <= 0:
            raise serializers.ValidationError(_("Payment amount must be positive."))
        return value
    
    def validate(self, data):
        """
        Validate the payment creation data.
        
        Args:
            data: Payment creation data to validate
            
        Returns:
            dict: Validated payment creation data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Set default status
        data['status'] = Payment.STATUS_PENDING
        
        # Validate subscription belongs to user
        if 'subscription' in data and data['subscription']:
            subscription = data['subscription']
            user = data['user']
            
            if subscription.user.id != user.id:
                raise serializers.ValidationError({
                    'subscription': _("Subscription must belong to the user making the payment.")
                })
            
            # Validate payment amount matches subscription plan price
            # This is a simple check that can be relaxed or made more complex as needed
            if 'amount' in data and data['amount'] != subscription.plan.price:
                raise serializers.ValidationError({
                    'amount': _("Payment amount (%(amount)s) does not match subscription plan price (%(price)s).") % {
                        'amount': data['amount'],
                        'price': subscription.plan.price
                    }
                })
        
        return data


class PaymentStatusUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating payment status.
    
    This serializer is used for payment status updates after processing.
    
    Permissions:
    - Update: Only system or admin users can update payment status
    """
    
    class Meta:
        model = Payment
        fields = ['status', 'transaction_id', 'payment_data', 'refund_reason']
    
    def validate(self, data):
        """
        Validate the payment status update data.
        
        Args:
            data: Payment status update data to validate
            
        Returns:
            dict: Validated payment status update data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Validate status transitions
        if 'status' in data:
            old_status = self.instance.status
            new_status = data['status']
            
            # Define valid status transitions
            valid_transitions = {
                Payment.STATUS_PENDING: [Payment.STATUS_COMPLETED, Payment.STATUS_FAILED],
                Payment.STATUS_COMPLETED: [Payment.STATUS_REFUNDED],
                Payment.STATUS_FAILED: [Payment.STATUS_PENDING],
                Payment.STATUS_REFUNDED: [],  # No transitions from refunded
            }
            
            if new_status not in valid_transitions[old_status]:
                valid_transitions_str = ', '.join(valid_transitions[old_status])
                raise serializers.ValidationError({
                    'status': _("Invalid status transition. From '%(old)s', valid transitions are: %(valid)s") % {
                        'old': old_status,
                        'valid': valid_transitions_str or _("none")
                    }
                })
            
            # If transitioning to refunded, require refund_reason
            if new_status == Payment.STATUS_REFUNDED and not data.get('refund_reason'):
                raise serializers.ValidationError({
                    'refund_reason': _("Refund reason is required when refunding a payment.")
                })
            
            # If transitioning to completed, require transaction_id
            if new_status == Payment.STATUS_COMPLETED and not data.get('transaction_id') and not self.instance.transaction_id:
                raise serializers.ValidationError({
                    'transaction_id': _("Transaction ID is required when completing a payment.")
                })
        
        return data


class UserPaymentHistorySerializer(serializers.ModelSerializer):
    """
    Serializer for displaying a user's payment history.
    
    This serializer is used for users to view their payment history.
    
    Permissions:
    - Read: Users can read their own payment history
    """
    
    subscription_plan = serializers.SerializerMethodField()
    
    def get_subscription_plan(self, obj):
        """Get the name of the subscription plan for this payment."""
        if obj.subscription and obj.subscription.plan:
            return obj.subscription.plan.name
        return None
    
    class Meta:
        model = Payment
        fields = [
            'id', 'amount', 'currency', 'payment_method', 
            'status', 'subscription_plan', 'created_at'
        ]
        read_only_fields = fields
