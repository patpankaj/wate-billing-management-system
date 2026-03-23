from django.contrib import admin
from .models import WaterMeter, Transaction, WaterUsageLog, PricingTier


@admin.register(WaterMeter)
class WaterMeterAdmin(admin.ModelAdmin):
    list_display = ('device_id', 'device_name', 'user', 'is_active', 'last_reading', 'last_sync', 'added_at')
    list_filter = ('is_active', 'added_at', 'last_sync')
    search_fields = ('device_id', 'device_name', 'user__username', 'user__email', 'meter_address')
    readonly_fields = ('id', 'added_at', 'last_sync')
    list_per_page = 50
    date_hierarchy = 'added_at'
    
    fieldsets = (
        ('Device Information', {
            'fields': ('id', 'device_id', 'device_name', 'meter_address', 'meter_type')
        }),
        ('User Assignment', {
            'fields': ('user',)
        }),
        ('Status & Readings', {
            'fields': ('is_active', 'last_reading', 'last_sync', 'added_at')
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'type', 'amount', 'currency', 'status', 'payment_method', 'created_at')
    list_filter = ('type', 'status', 'payment_method', 'created_at')
    search_fields = (
        'user__username', 
        'user__email',
        'razorpay_order_id', 
        'razorpay_payment_id',
        'water_device_id',
        'water_device_name',
        'description'
    )
    readonly_fields = ('id', 'created_at', 'updated_at')
    list_per_page = 50
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Transaction Details', {
            'fields': ('id', 'user', 'type', 'amount', 'currency', 'status', 'payment_method', 'description')
        }),
        ('Razorpay Information', {
            'fields': ('razorpay_order_id', 'razorpay_payment_id', 'razorpay_signature'),
            'classes': ('collapse',)
        }),
        ('Water Usage Details', {
            'fields': (
                'water_device_id', 
                'water_device_name', 
                'water_liters_consumed',
                'water_price_per_hundred_liters',
                'water_reading_date'
            ),
            'classes': ('collapse',)
        }),
        ('Water Purchase Details', {
            'fields': (
                'water_liters_purchased',
                'water_balance_before',
                'water_balance_after'
            ),
            'classes': ('collapse',)
        }),
        ('Wallet Balance', {
            'fields': ('balance_before', 'balance_after'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('metadata', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user')


@admin.register(WaterUsageLog)
class WaterUsageLogAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user', 
        'device_id', 
        'device_name',
        'usage_liters', 
        'usage_cost',
        'paid_from',
        'reading_timestamp',
        'created_at'
    )
    list_filter = ('paid_from', 'created_at', 'reading_timestamp')
    search_fields = (
        'device_id', 
        'device_name', 
        'user__username',
        'user__email',
        'meter_address'
    )
    readonly_fields = ('id', 'created_at')
    list_per_page = 50
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('User & Device', {
            'fields': ('id', 'user', 'device_id', 'device_name', 'meter_address')
        }),
        ('Reading Details', {
            'fields': (
                'reading_accumulated_usage',
                'reading_surplus_variables',
                'reading_total_purchase_variables',
                'reading_purchase_times',
                'reading_valve_status',
                'reading_battery_status',
                'reading_timestamp'
            )
        }),
        ('Usage & Cost', {
            'fields': (
                'usage_liters',
                'usage_cost',
                'usage_price_per_hundred_liters',
                'paid_from',
                'transaction'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user', 'transaction')


@admin.register(PricingTier)
class PricingTierAdmin(admin.ModelAdmin):
    list_display = ('user', 'tier_order', 'limit_liters', 'price_per_hundred_liters')
    list_filter = ('user',)
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('id',)
    ordering = ('user', 'tier_order')
    list_per_page = 50
    
    fieldsets = (
        ('Tier Information', {
            'fields': ('id', 'user', 'tier_order')
        }),
        ('Pricing Details', {
            'fields': ('limit_liters', 'price_per_hundred_liters')
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user')
