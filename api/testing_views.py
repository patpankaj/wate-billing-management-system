from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.conf import settings
from decimal import Decimal
import uuid
import random
from datetime import datetime

from accounts.models import User
from metering.models import WaterMeter, WaterUsageLog, Transaction, PricingTier
from api.serializers import UserSerializer, WaterMeterSerializer, WaterUsageLogSerializer
from api.services import WalletService
from metering.services.pricing_service import PricingService

wallet_service = WalletService()

@api_view(['POST'])
@permission_classes([AllowAny])
def setup_test_user(request):
    """
    Create or reset a test user with specific balance
    POST /api/testing/setup-user
    {
        "email": "test@example.com", (optional)
        "initialBalance": 1000.00,
        "pricingRate": 10.00
    }
    """
    try:
        email = request.data.get('email', f'test_user_{uuid.uuid4().hex[:8]}@example.com')
        initial_balance = float(request.data.get('initialBalance', 1000.00))
        pricing_rate = float(request.data.get('pricingRate', 10.00))
        
        # Check if user exists, if so reset them, otherwise create
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'username': email.split('@')[0], 
                'first_name': 'Test User',
                'phone': '9999999999',
                'is_active': True
            }
        )
        
        if created:
            user.set_password('testpass123')
        
        # Reset wallet
        user.wallet_balance = Decimal(str(initial_balance))
        user.pricing_plan_ordinary_rate = Decimal(str(pricing_rate))
        user.save()
        
        return Response({
            'message': 'Test user setup successful',
            'user': UserSerializer(user).data,
            'password': 'testpass123' if created else 'unchanged'
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def setup_test_meter(request):
    """
    Add a test meter to the user
    POST /api/testing/setup-meter
    {
        "userId": "uuid",
        "deviceId": "TEST_METER_001" (optional, auto-generated if empty)
    }
    """
    try:
        user_id = request.data.get('userId')
        device_id = request.data.get('deviceId', f'TEST_METER_{uuid.uuid4().hex[:6].upper()}')
        
        user = User.objects.get(id=user_id)
        
        # Check if exists
        meter, created = WaterMeter.objects.get_or_create(
            device_id=device_id,
            defaults={
                'user': user,
                'device_name': 'Test Meter',
                'meter_type': 'Simulation',
                'is_active': True
            }
        )
        
        if not created and meter.user != user:
             return Response({'error': 'Meter exists but belongs to another user'}, status=400)
             
        return Response({
            'message': 'Test meter setup successful',
            'meter': WaterMeterSerializer(meter).data
        })
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=404)
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([AllowAny])
def simulate_usage(request):
    """
    Simulate sending a reading from the meter
    POST /api/testing/simulate-usage
    {
        "userId": "uuid",
        "deviceId": "TEST_METER_001",
        "litersConsumed": 50.0  (Increment to add)
    }
    """
    try:
        user_id = request.data.get('userId')
        device_id = request.data.get('deviceId')
        liters_consumed = float(request.data.get('litersConsumed', 10.0))
        
        user = User.objects.get(id=user_id)
        
        # Get last reading to simulate accumulation
        last_log = WaterUsageLog.objects.filter(
            user=user, 
            device_id=device_id
        ).order_by('-created_at').first()
        
        last_accumulated = float(last_log.reading_accumulated_usage) if last_log else 0.0
        new_accumulated = last_accumulated + liters_consumed
        
        # Construct reading object expected by calculate logic
        reading = {
            'accumulatedUsage': new_accumulated,
            'deviceName': 'Test Meter',
            'meterAddress': 'Simulated Address',
            'surplusVariables': 0,
            'totalPurchaseVariables': 0,
            'purchaseTimes': 0,
            'valveStatus': 'open',
            'batteryStatus': '100%'
        }
        
        # Calculate cost
        cost_breakdown = PricingService.calculate_cost(user, liters_consumed)
        
        # Deduct wallet
        payment_result = wallet_service.deduct_for_water_payment(user_id, cost_breakdown['totalCost'], {
            'deviceId': device_id,
            'deviceName': 'Test Meter',
            'litersConsumed': liters_consumed,
            'pricePerHundredLiters': float(user.pricing_plan_ordinary_rate),
            'readingDate': datetime.now()
        })
        
        # Create Log
        usage_log = WaterUsageLog.objects.create(
            user=user,
            device_id=device_id,
            device_name='Test Meter',
            reading_accumulated_usage=Decimal(str(new_accumulated)),
            reading_timestamp=datetime.now(),
            usage_liters=Decimal(str(liters_consumed)),
            usage_cost=Decimal(str(cost_breakdown['totalCost'])),
            usage_price_per_hundred_liters=user.pricing_plan_ordinary_rate,
            paid_from='wallet',
            transaction=payment_result['transaction']
        )
        
        user.refresh_from_db()
        return Response({
            'message': 'Simulation successful',
            'usageLog': WaterUsageLogSerializer(usage_log).data,
            'costBreakdown': cost_breakdown,
            'newBalance': float(user.wallet_balance)
        })

    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=404)
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([AllowAny])
def get_test_results(request, user_id):
    """
    Get current state for validation
    GET /api/testing/results/<user_id>
    """
    try:
        user = User.objects.get(id=user_id)
        
        # Get recent logs
        logs = WaterUsageLog.objects.filter(user=user).order_by('-created_at')[:5]
        
        # Get recent transactions
        transactions = Transaction.objects.filter(user=user).order_by('-created_at')[:5]
        
        return Response({
            'user': UserSerializer(user).data,
            'recent_usage': WaterUsageLogSerializer(logs, many=True).data,
            # Simple list of transaction summaries
            'recent_transactions': [
                {
                    'type': t.type,
                    'amount': float(t.amount),
                    'status': t.status,
                    'date': t.created_at
                } for t in transactions
            ]
        })
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=404)
