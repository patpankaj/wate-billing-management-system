from rest_framework import serializers
from accounts.models import User
from metering.models import WaterMeter, Transaction, WaterUsageLog, PricingTier


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'phone', 'wallet_balance', 'wallet_currency',
                  'water_balance', 'pricing_plan_type', 'pricing_plan_ordinary_rate',
                  'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['name', 'email', 'phone', 'password']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        email = validated_data.get('email')
        username = email.split('@')[0]
        # Ensure username uniqueness (basic implementation)
        original_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1
            
        validated_data['username'] = username
        user = User.objects.create_user(**validated_data)
        return user


class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class WaterMeterSerializer(serializers.ModelSerializer):
    class Meta:
        model = WaterMeter
        fields = ['id', 'device_id', 'device_name', 'meter_address', 'meter_type', 'added_at']
        read_only_fields = ['id', 'added_at']


class PricingTierSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricingTier
        fields = ['id', 'limit_liters', 'price_per_hundred_liters', 'tier_order']
        read_only_fields = ['id']


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ['id', 'user', 'type', 'amount', 'currency', 'status', 'payment_method',
                  'razorpay_order_id', 'razorpay_payment_id', 'razorpay_signature',
                  'water_device_id', 'water_device_name', 'water_liters_consumed',
                  'water_price_per_hundred_liters', 'water_reading_date',
                  'balance_before', 'balance_after', 'description', 'metadata',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class WaterUsageLogSerializer(serializers.ModelSerializer):
    transaction = TransactionSerializer(read_only=True)

    class Meta:
        model = WaterUsageLog
        fields = ['id', 'user', 'device_id', 'device_name', 'meter_address',
                  'reading_accumulated_usage', 'reading_surplus_variables',
                  'reading_total_purchase_variables', 'reading_purchase_times',
                  'reading_valve_status', 'reading_battery_status', 'reading_timestamp',
                  'usage_liters', 'usage_cost', 'usage_price_per_hundred_liters',
                  'paid_from', 'transaction', 'created_at']
        read_only_fields = ['id', 'created_at']


class CreateOrderSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class VerifyPaymentSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    orderId = serializers.CharField()
    paymentId = serializers.CharField()
    signature = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class AddMeterSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    deviceId = serializers.CharField()
    deviceName = serializers.CharField(required=False, allow_blank=True)
    meterAddress = serializers.CharField(required=False, allow_blank=True)
    meterType = serializers.CharField(required=False, allow_blank=True)


class RecordUsageSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    deviceId = serializers.CharField()
    reading = serializers.DictField()


class UpdatePricingPlanSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    pricingPlan = serializers.DictField()


class CalculateCostSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    liters = serializers.DecimalField(max_digits=12, decimal_places=2)


class PurchaseWaterSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    orderId = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    paymentId = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    signature = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class CalculateLitersSerializer(serializers.Serializer):
    userId = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
