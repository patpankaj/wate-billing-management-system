"""
URL configuration for water_billing_system project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

def home_redirect(request):
    """Redirect root URL to dashboard or login"""
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    return redirect('accounts:login')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_redirect, name='home'),
    path('accounts/', include('accounts.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('billing/', include('billing.urls')),
    path('clients/', include('clients.urls')),
    path('categories/', include('categories.urls')),
    path('metering/', include('metering.urls')),
    path('api/', include('api.urls')),
    path('', include('api.urls')),  # Expose API routes at root for legacy client compatibility
]

# Serve media files in development
if settings.DEBUG:
    try:
        import debug_toolbar
        urlpatterns += [
            path('__debug__/', include('debug_toolbar.urls')),
        ]
    except ImportError:
        pass

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Custom admin site headers
admin.site.site_header = "Water Billing Management System"
admin.site.site_title = "WBMS Admin"
admin.site.index_title = "Welcome to WBMS Administration"
