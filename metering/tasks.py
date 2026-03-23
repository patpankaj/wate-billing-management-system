import requests
import logging
from django.conf import settings
from .models import WaterMeter, WaterUsageLog, Transaction
from .utils import send_alert
from django.utils import timezone
from decimal import Decimal
from django.db import transaction

logger = logging.getLogger(__name__)

def fetch_meter_readings():
    """Fetch data from Smart Meter API for all registered meters"""
    api_url = getattr(settings, 'SMART_METER_API_URL', None)
    if not api_url:
        logger.warning("SMART_METER_API_URL not configured")
        return

    meters = WaterMeter.objects.all()
    for meter in meters:
        try:
            # Simulated API call - replace with actual API request
            # response = requests.get(f"{api_url}/readings/{meter.device_id}")
            # data = response.json()
            
            # Placeholder for demonstration
            data = {
                'accumulated_usage': 123.45,
                'valve_status': 'open',
                'battery_status': 'good',
                'reading': {'raw': 'data'}
            }
            
            process_meter_reading(meter, data)
        except Exception as e:
            logger.error(f"Error fetching reading for meter {meter.device_id}: {str(e)}")

def process_meter_reading(meter, data):
    """Process reading, handle billing and alerts"""
    user = meter.user
    
    # Skip processing if meter has no assigned user
    if user is None:
        logger.info(f"Skipping reading for meter {meter.device_id} - no user assigned")
        return
    
    # Calculate usage since last log
    last_log = WaterUsageLog.objects.filter(device_id=meter.device_id).order_by('-reading_timestamp').first()
    accumulated = Decimal(str(data.get('accumulated_usage', 0)))
    
    usage_liters = accumulated - (last_log.reading_accumulated_usage if last_log else 0)
    
    if usage_liters <= 0:
        return

    # Calculate cost based on user pricing plan
    cost = 0
    price_per_hundred = 0
    if user.pricing_plan_type == 'ordinary':
        price_per_hundred = user.ordinary_rate
        cost = (usage_liters / 100) * price_per_hundred
    else:
        # Tiered pricing logic
        from .services.pricing_service import PricingService
        cost, price_per_hundred = PricingService.calculate_cost(user, usage_liters)

    with transaction.atomic():
        # Create Transaction
        trans = Transaction.objects.create(
            user=user,
            type='water_payment',
            amount=cost,
            status='success',
            payment_method='wallet',
            water_device_id=meter.device_id,
            water_device_name=meter.device_name,
            water_liters_consumed=usage_liters,
            water_price_per_hundred_liters=price_per_hundred,
            water_reading_date=timezone.now(),
            balance_before=user.wallet_balance,
            balance_after=user.wallet_balance - cost,
            description=f"Automatic payment for {usage_liters}L consumption"
        )

        # Update User Wallet
        user.wallet_balance -= cost
        user.save()

        # Create Usage Log
        WaterUsageLog.objects.create(
            user=user,
            transaction=trans,
            device_id=meter.device_id,
            device_name=meter.device_name,
            reading_accumulated_usage=accumulated,
            reading_valve_status=data.get('valve_status'),
            reading_battery_status=data.get('battery_status'),
            reading_timestamp=timezone.now(),
            usage_liters=usage_liters,
            usage_cost=cost,
            usage_price_per_hundred_liters=price_per_hundred
        )

        # Send Alerts
        send_alert(
            user, 
            "Water Usage & Payment Alert", 
            f"Your meter {meter.device_name} recorded {usage_liters}L usage. "
            f"₹{cost:.2f} has been deducted from your wallet. "
            f"Remaining balance: ₹{user.wallet_balance:.2f}"
        )

        # Low balance alert
        if user.wallet_balance < 50:
             send_alert(
                user, 
                "Low Wallet Balance", 
                f"Your wallet balance is low: ₹{user.wallet_balance:.2f}. Please recharge to avoid service interruption."
            )
