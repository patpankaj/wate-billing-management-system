from django.db import models
from accounts.models import User
from billing.models import Billing
import uuid

class WaterMeter(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='water_meters', null=True)
    device_id = models.CharField(max_length=255, unique=True)
    # NEW: MAC address for Bluetooth pairing (unique, nullable)
    mac_address = models.CharField(max_length=17, unique=True, blank=True, null=True,
                                   help_text="MAC address of the meter, e.g. EC:30:8E:71:4E:99")
    device_name = models.CharField(max_length=255, blank=True, null=True)
    meter_address = models.CharField(max_length=255, blank=True, null=True)
    meter_type = models.CharField(max_length=100, blank=True, null=True)
    added_at = models.DateTimeField(auto_now_add=True)
    
    # Existing fields
    is_active = models.BooleanField(default=True)
    last_sync = models.DateTimeField(null=True, blank=True)
    last_reading = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    
    # 🔹 NEW FIELDS for detailed meter info (as seen in mobile app)
    meter_caliber = models.FloatField(default=10.0, help_text="Liters per unit")
    product_version = models.CharField(max_length=20, blank=True, null=True, default='0x05')
    PAYMENT_MODE_CHOICES = [
        ('ordinary', 'Ordinary'),
        ('prepaid', 'Prepaid'),
    ]
    payment_mode = models.CharField(
        max_length=20,
        choices=PAYMENT_MODE_CHOICES,
        default='ordinary'
    )
    
    class Meta:
        db_table = 'wbms_water_meters'
        unique_together = ['user', 'device_id']
        indexes = [
            models.Index(fields=['user', 'device_id']),
            models.Index(fields=['mac_address']),   # added index for fast lookup
        ]

    def __str__(self):
        username = self.user.username if self.user else "Unassigned"
        return f"{self.device_name or self.device_id} - {username}"


class PricingTier(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pricing_tiers')
    limit_liters = models.IntegerField()
    price_per_hundred_liters = models.DecimalField(max_digits=10, decimal_places=2)
    tier_order = models.IntegerField(default=0)

    class Meta:
        db_table = 'wbms_pricing_tiers'
        ordering = ['tier_order']
        indexes = [
            models.Index(fields=['user', 'tier_order']),
        ]

    def __str__(self):
        return f"Tier {self.tier_order} - {self.user.username}"


class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('wallet_credit', 'Wallet Credit'),
        ('water_payment', 'Water Payment'),
        ('water_purchase', 'Water Purchase'),
        ('refund', 'Refund'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]

    PAYMENT_METHODS = [
        ('razorpay', 'Razorpay'),
        ('wallet', 'Wallet'),
        ('upi', 'UPI'),
        ('card', 'Card'),
        ('netbanking', 'Net Banking'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='transactions', null=True)
    type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='razorpay')

    # Razorpay details
    razorpay_order_id = models.CharField(max_length=255, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=255, blank=True, null=True)

    # Water usage details
    water_device_id = models.CharField(max_length=255, blank=True, null=True)
    water_device_name = models.CharField(max_length=255, blank=True, null=True)
    water_liters_consumed = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    water_price_per_hundred_liters = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    water_reading_date = models.DateTimeField(blank=True, null=True)

    # Water purchase details (for prepaid water)
    water_liters_purchased = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    water_balance_before = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    water_balance_after = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)

    # Wallet balance (for wallet transactions)
    balance_before = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    metadata = models.JSONField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'wbms_transactions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['razorpay_order_id']),
            models.Index(fields=['razorpay_payment_id']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        username = self.user.username if self.user else "Unassigned"
        return f"{self.type} - {self.amount} {self.currency} - {username}"


class WaterUsageLog(models.Model):
    PAID_FROM_CHOICES = [
        ('wallet', 'Wallet'),
        ('direct_payment', 'Direct Payment'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='usage_logs', null=True)
    device_id = models.CharField(max_length=255)
    device_name = models.CharField(max_length=255, blank=True, null=True)
    meter_address = models.CharField(max_length=255, blank=True, null=True)

    # Reading details
    reading_accumulated_usage = models.DecimalField(max_digits=15, decimal_places=2)
    reading_surplus_variables = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    reading_total_purchase_variables = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    reading_purchase_times = models.IntegerField(blank=True, null=True)
    reading_valve_status = models.CharField(max_length=50, blank=True, null=True)
    reading_battery_status = models.CharField(max_length=50, blank=True, null=True)
    reading_timestamp = models.DateTimeField()

    # Usage since last reading
    usage_liters = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    usage_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    usage_price_per_hundred_liters = models.DecimalField(max_digits=10, decimal_places=2)

    paid_from = models.CharField(max_length=20, choices=PAID_FROM_CHOICES, default='wallet')
    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='usage_logs'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wbms_water_usage_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'device_id', '-created_at']),
            models.Index(fields=['device_id']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        username = self.user.username if self.user else "Unassigned"
        return f"{self.device_name or self.device_id} - {self.usage_liters}L - {username}"