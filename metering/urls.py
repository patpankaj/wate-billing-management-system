from django.urls import path
from . import views

app_name = 'metering'

urlpatterns = [
    # Existing URLs
    path('', views.meter_list, name='meter_list'),
    path('add/', views.add_meter, name='add_meter'),
    path('sync/', views.meter_sync, name='meter_sync'),
    path('usage-logs/', views.usage_log_list, name='usage_log_list'),
    path('transactions/', views.transaction_list, name='transaction_list'),
    path('pricing-tiers/', views.pricing_tier_list, name='pricing_tier_list'),
    
    # CRUD operations - using UUID
    path('meter/<uuid:pk>/', views.meter_detail, name='meter_detail'),
    path('meter/<uuid:pk>/edit/', views.meter_update, name='meter_update'),
    path('meter/<uuid:pk>/delete/', views.meter_delete, name='meter_delete'),
    
    # 🔹 NEW VALVE CONTROL URL
    path('meter/<uuid:pk>/valve/', views.valve_control, name='valve_control'),
    
    # Report URLs - using UUID
    path('meter/<uuid:pk>/billing-report/', views.meter_billing_report, name='meter_billing_report'),
    path('meter/<uuid:pk>/usage-report/', views.meter_usage_report, name='meter_usage_report'),
    path('reports/', views.meter_reports, name='meter_reports'),
    
    # Export URLs - using UUID
    path('meter/<uuid:pk>/export/csv/', views.export_meter_report_csv, name='export_meter_report_csv'),
    path('meter/<uuid:pk>/export/pdf/', views.export_meter_report_pdf, name='export_meter_report_pdf'),
    path('export/all/csv/', views.export_all_meters_csv, name='export_all_meters_csv'),
    path('export/all/pdf/', views.export_all_meters_pdf, name='export_all_meters_pdf'),
    path('print/<uuid:pk>/', views.print_meter_report, name='print_meter_report'),
    
    # API URLs - using UUID
    path('api/sync-meter/<uuid:meter_id>/', views.api_sync_meter, name='api_sync_meter'),
    path('api/get-meter-stats/<uuid:meter_id>/', views.api_get_meter_stats, name='api_get_meter_stats'),
]