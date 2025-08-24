"""
Notification Template Serializer for Captive Portal.

This module defines serializers for the NotificationTemplate model.

TODO:
- Implement NotificationTemplateSerializer for full model
- Add NotificationTemplateCreateSerializer for template creation
- Implement NotificationTemplateUpdateSerializer for template updates
- Add field validation
"""

"""
Notification Template Serializer for Captive Portal.

This module defines serializers for the NotificationTemplate model, handling CRUD operations
with appropriate validations and permission controls.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from notifications.models import NotificationTemplate


class NotificationTemplateSerializer(serializers.ModelSerializer):
    """
    Serializer for NotificationTemplate model.
    
    This serializer is used for notification template management operations.
    
    Permissions:
    - Read: Admin users can read all templates
    - Write: Admin users can create/update/delete templates
    """
    
    type_display = serializers.SerializerMethodField()
    category_display = serializers.SerializerMethodField()
    
    def get_type_display(self, obj):
        """Get the display name of the template type."""
        return obj.get_type_display()
    
    def get_category_display(self, obj):
        """Get the display name of the template category."""
        return obj.get_category_display()
    
    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'type', 'type_display', 'category',
            'category_display', 'subject', 'content', 'variables',
            'html_content', 'description', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_name(self, value):
        """
        Validate template name.
        
        Args:
            value: Template name to validate
            
        Returns:
            str: Validated template name
            
        Raises:
            serializers.ValidationError: If template name is invalid or already exists
        """
        # Check if name is being updated and is different
        if self.instance and self.instance.name == value:
            return value
            
        # Check if name is already in use
        if NotificationTemplate.objects.filter(name=value).exists():
            raise serializers.ValidationError(_("A template with this name already exists."))
            
        return value
    
    def validate_type(self, value):
        """
        Validate template type.
        
        Args:
            value: Template type to validate
            
        Returns:
            str: Validated template type
            
        Raises:
            serializers.ValidationError: If template type is invalid
        """
        valid_types = dict(NotificationTemplate.TYPE_CHOICES).keys()
        if value not in valid_types:
            valid_types_str = ', '.join(valid_types)
            raise serializers.ValidationError(
                _("Invalid template type. Must be one of: %(valid_types)s") % {'valid_types': valid_types_str}
            )
        return value
    
    def validate_category(self, value):
        """
        Validate template category.
        
        Args:
            value: Template category to validate
            
        Returns:
            str: Validated template category
            
        Raises:
            serializers.ValidationError: If template category is invalid
        """
        valid_categories = dict(NotificationTemplate.CATEGORY_CHOICES).keys()
        if value not in valid_categories:
            valid_categories_str = ', '.join(valid_categories)
            raise serializers.ValidationError(
                _("Invalid template category. Must be one of: %(valid_categories)s") % {'valid_categories': valid_categories_str}
            )
        return value
    
    def validate_content(self, value):
        """
        Validate template content.
        
        Args:
            value: Template content to validate
            
        Returns:
            str: Validated template content
            
        Raises:
            serializers.ValidationError: If template content is invalid
        """
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError(_("Template content cannot be empty."))
            
        return value
    
    def validate_variables(self, value):
        """
        Validate template variables.
        
        Args:
            value: Template variables to validate
            
        Returns:
            list: Validated template variables
            
        Raises:
            serializers.ValidationError: If template variables are invalid
        """
        if not isinstance(value, list):
            raise serializers.ValidationError(_("Variables must be a list of variable names."))
            
        # Check that all variables are strings
        for var in value:
            if not isinstance(var, str):
                raise serializers.ValidationError(_("All variables must be strings."))
                
        return value
    
    def validate(self, data):
        """
        Validate the complete template data.
        
        Args:
            data: Template data to validate
            
        Returns:
            dict: Validated template data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        # Check that email templates have a subject
        if data.get('type') == NotificationTemplate.TYPE_EMAIL and not data.get('subject'):
            raise serializers.ValidationError({
                'subject': _("Subject is required for email templates.")
            })
            
        # Check variables used in content
        if 'content' in data and 'variables' in data:
            content = data['content']
            variables = data['variables']
            
            # Extract variables used in content ({{variable}})
            import re
            used_vars = set(re.findall(r'\{\{\s*(\w+)\s*\}\}', content))
            
            # Check that all used variables are declared
            undeclared_vars = used_vars - set(variables)
            if undeclared_vars:
                raise serializers.ValidationError({
                    'variables': _("The following variables are used in content but not declared: %(vars)s") % {
                        'vars': ", ".join(undeclared_vars)
                    }
                })
                
            # If HTML content is provided, check variables there too
            if 'html_content' in data and data['html_content']:
                html_content = data['html_content']
                html_used_vars = set(re.findall(r'\{\{\s*(\w+)\s*\}\}', html_content))
                
                html_undeclared_vars = html_used_vars - set(variables)
                if html_undeclared_vars:
                    raise serializers.ValidationError({
                        'variables': _("The following variables are used in HTML content but not declared: %(vars)s") % {
                            'vars': ", ".join(html_undeclared_vars)
                        }
                    })
        
        return data


class NotificationTemplateListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing notification templates.
    
    This serializer is used for displaying template lists in admin interfaces.
    
    Permissions:
    - Read: Admin users can list templates
    """
    
    type_display = serializers.SerializerMethodField()
    category_display = serializers.SerializerMethodField()
    
    def get_type_display(self, obj):
        """Get the display name of the template type."""
        return obj.get_type_display()
    
    def get_category_display(self, obj):
        """Get the display name of the template category."""
        return obj.get_category_display()
    
    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'type', 'type_display', 'category',
            'category_display', 'is_active', 'updated_at'
        ]
        read_only_fields = fields


class NotificationTemplateDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed notification template information.
    
    This serializer is used for displaying detailed template information.
    
    Permissions:
    - Read: Admin users can view template details
    """
    
    type_display = serializers.SerializerMethodField()
    category_display = serializers.SerializerMethodField()
    
    def get_type_display(self, obj):
        """Get the display name of the template type."""
        return obj.get_type_display()
    
    def get_category_display(self, obj):
        """Get the display name of the template category."""
        return obj.get_category_display()
    
    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'type', 'type_display', 'category',
            'category_display', 'subject', 'content', 'variables',
            'html_content', 'description', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields


class TemplateRenderTestSerializer(serializers.Serializer):
    """
    Serializer for testing template rendering.
    
    This serializer is used for testing template rendering with sample data.
    
    Permissions:
    - Create: Admin users can test templates
    """
    
    template_id = serializers.IntegerField(
        required=True,
        help_text=_('ID of the template to test')
    )
    context = serializers.JSONField(
        required=True,
        help_text=_('Context variables for template rendering')
    )
    
    def validate_template_id(self, value):
        """
        Validate template ID.
        
        Args:
            value: Template ID to validate
            
        Returns:
            int: Validated template ID
            
        Raises:
            serializers.ValidationError: If template ID is invalid
        """
        try:
            template = NotificationTemplate.objects.get(id=value)
        except NotificationTemplate.DoesNotExist:
            raise serializers.ValidationError(_("Template with this ID does not exist."))
            
        return value
    
    def validate_context(self, value):
        """
        Validate template context.
        
        Args:
            value: Template context to validate
            
        Returns:
            dict: Validated template context
            
        Raises:
            serializers.ValidationError: If template context is invalid
        """
        if not isinstance(value, dict):
            raise serializers.ValidationError(_("Context must be a JSON object."))
            
        return value
    
    def validate(self, data):
        """
        Validate the template test data.
        
        Args:
            data: Template test data to validate
            
        Returns:
            dict: Validated template test data
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        template_id = data['template_id']
        context = data['context']
        
        # Get the template
        template = NotificationTemplate.objects.get(id=template_id)
        
        # Check that all required variables are provided
        is_valid, missing_vars = template.validate_variables(context)
        if not is_valid:
            raise serializers.ValidationError({
                'context': _("Missing required variables: %(vars)s") % {'vars': ", ".join(missing_vars)}
            })
            
        return data
