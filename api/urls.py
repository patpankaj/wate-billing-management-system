from django.urls import path, include
from . import views

urlpatterns = [
    # Auth routes
    path('auth/register', views.register, name='register'),
    path('auth/login', views.login, name='login'),

    # Wallet routes (authenticated user - no user_id needed)
    path('wallet/balance/', views.get_my_balance, name='get_my_balance'),
    path('wallet/transactions/', views.get_my_transactions, name='get_my_transactions'),
    
    # Wallet routes (with user_id - for admin/testing)
    path('wallet/balance/<int:user_id>', views.get_balance, name='get_balance'),
    path('wallet/create-order', views.create_order, name='create_order'),
    path('wallet/verify-payment', views.verify_payment, name='verify_payment'),
    path('wallet/transactions/<int:user_id>', views.get_transactions, name='get_transactions'),

    # Water meter routes
    path('meters/add', views.add_meter, name='add_meter'),
    path('meters/record-usage', views.record_usage, name='record_usage'),
    path('meters/usage/<int:user_id>', views.get_usage, name='get_usage'),

    # Pricing routes
    path('pricing/update', views.update_pricing, name='update_pricing'),
    path('pricing/calculate', views.calculate_cost, name='calculate_cost'),

    # Water purchase routes (prepaid system)
    path('water/purchase', views.purchase_water, name='purchase_water'),
    path('water/balance/<int:user_id>', views.get_water_balance, name='get_water_balance'),
    path('water/calculate-liters', views.calculate_liters, name='calculate_liters'),
    path('water/purchases/<int:user_id>', views.get_purchase_history, name='get_purchase_history'),

    # Health check
    path('health', views.health_check, name='health_check'),

    # Testing API
    path('testing/', include('api.testing_urls')),

    # Missing API Endpoints (Fixing 404s)
    path('meters/', views.get_all_meters, name='get_all_meters'),
    path('devices/', views.get_devices, name='get_devices'),
    path('water-meters/', views.get_water_meters, name='get_water_meters'),
    path('user/meters/', views.get_user_meters, name='get_user_meters'),

        # ===== Metering API endpoints (from documentation) =====
    path('metering/api/sync-meter/<str:device_id>/', views.sync_meter, name='sync_meter'),
    path('metering/api/get-meter-stats/<str:device_id>/', views.get_meter_stats, name='get_meter_stats'),
]
