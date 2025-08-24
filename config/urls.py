"""
URL Configuration for Captive Portal.

This module defines the URL patterns for the entire project, including API endpoints
and admin interface. It integrates Swagger/OpenAPI documentation.

TODO:
- Add URL patterns for each app
- Configure Swagger/OpenAPI documentation
- Set up admin interface URLs
- Configure API versioning if needed
"""

from django.contrib import admin
from django.urls import include, path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

schema_view = get_schema_view(
    openapi.Info(
        title="Captive Portal API",
        default_version='v1',
        description="API documentation for Captive Portal system",
        terms_of_service="https://www.example.com/terms/",
        contact=openapi.Contact(email="contact@example.com"),
        license=openapi.License(name="Proprietary License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

# API URL patterns
api_v1_patterns = [
    path('accounts/', include('accounts.urls')),
    path('billing/', include('billing.urls')),
    path('access/', include('access.urls')),
    path('audit/', include('audit.urls')),
    path('notifications/', include('notifications.urls')),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include(api_v1_patterns)),
    
    # Swagger/OpenAPI documentation
    path('swagger<format>/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

# Custom error handlers
handler400 = 'core.exceptions.error_handler.bad_request_handler'
handler403 = 'core.exceptions.error_handler.permission_denied_handler'
handler404 = 'core.exceptions.error_handler.not_found_handler'
handler500 = 'core.exceptions.error_handler.server_error_handler'