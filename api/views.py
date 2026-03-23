# api/views.py
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from django.db.models import Sum

from accounts.models import User
from metering.models import WaterMeter, WaterUsageLog, Transaction
from .serializers import (
    UserSerializer, UserRegistrationSerializer, UserLoginSerializer,
    WaterMeterSerializer, TransactionSerializer, WaterUsageLogSerializer,
    CreateOrderSerializer, VerifyPaymentSerializer, AddMeterSerializer,
    RecordUsageSerializer, UpdatePricingPlanSerializer, CalculateCostSerializer,
    PurchaseWaterSerializer, CalculateLitersSerializer
)
from .services import RazorpayService, WalletService, WaterPurchaseService
from metering.services.pricing_service import PricingService
from .websocket_utils import send_usage_update, send_payment_update

# Initialize services
razorpay_service = RazorpayService()
wallet_service = WalletService()
pricing_service = PricingService()
water_purchase_service = WaterPurchaseService()


# ==================== AUTH ROUTES ====================

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """
    Register new user
    POST /api/auth/register
    """
    try:
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            response_serializer = UserSerializer(user)
            return Response({
                'message': 'User registered successfully',
                'user': response_serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """
    Login user
    POST /api/auth/login
    """
    try:
        serializer = UserLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.check_password(password):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        response_serializer = UserSerializer(user)
        refresh = RefreshToken.for_user(user)

        return Response({
            'message': 'Login successful',
            'user': response_serializer.data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== WALLET ROUTES ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def get_balance(request, user_id):
    try:
        balance = wallet_service.get_balance(user_id)
        return Response({'balance': float(balance)})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_my_balance(request):
    try:
        balance = wallet_service.get_balance(request.user.id)
        return Response({'balance': float(balance)})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def create_order(request):
    try:
        serializer = CreateOrderSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(serializer.validated_data['userId'])
        amount = float(serializer.validated_data['amount'])

        if amount <= 0:
            return Response({'error': 'Invalid amount'}, status=status.HTTP_400_BAD_REQUEST)

        order = razorpay_service.create_order(amount, user_id)

        return Response({
            'orderId': order['id'],
            'amount': order['amount'],
            'currency': order['currency'],
            'keyId': settings.RAZORPAY_KEY_ID
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_payment(request):
    # Debug: log the incoming payload
    print("VERIFY PAYLOAD:", request.data)
    try:
        serializer = VerifyPaymentSerializer(data=request.data)
        if not serializer.is_valid():
            print("Serializer errors:", serializer.errors)
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(serializer.validated_data['userId'])
        order_id = serializer.validated_data['orderId']
        payment_id = serializer.validated_data['paymentId']
        signature = serializer.validated_data['signature']
        amount = float(serializer.validated_data['amount'])

        try:
            is_valid = razorpay_service.verify_payment_signature(order_id, payment_id, signature)
            print(f"Signature verification result: {is_valid}")
        except Exception as e:
            print("Signature verification exception:", str(e))
            is_valid = False

        if not is_valid:
            user = User.objects.get(id=user_id)
            Transaction.objects.create(
                user=user,
                type='wallet_credit',
                amount=Decimal(str(amount)),
                status='failed',
                razorpay_order_id=order_id,
                razorpay_payment_id=payment_id,
                description='Payment verification failed'
            )
            return Response({'error': 'Invalid payment signature'}, status=status.HTTP_400_BAD_REQUEST)

        result = wallet_service.credit_wallet(user_id, amount, {
            'orderId': order_id,
            'paymentId': payment_id,
            'signature': signature
        })

        transaction_serializer = TransactionSerializer(result['transaction'])
        send_payment_update(user_id, {
            'balance': float(result['user'].wallet_balance),
            'amount': float(amount),
            'transaction_id': str(result['transaction'].id)
        })

        return Response({
            'message': 'Wallet recharged successfully',
            'balance': float(result['user'].wallet_balance),
            'transaction': transaction_serializer.data
        })
    except Exception as e:
        print("Verify payment exception:", str(e))
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_transactions(request, user_id):
    try:
        limit = int(request.GET.get('limit', 20))
        skip = int(request.GET.get('skip', 0))
        transactions = wallet_service.get_transaction_history(user_id, limit, skip)
        serializer = TransactionSerializer(transactions, many=True)
        return Response({'transactions': serializer.data})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_my_transactions(request):
    try:
        limit = int(request.GET.get('limit', 20))
        skip = int(request.GET.get('skip', 0))
        transactions = wallet_service.get_transaction_history(request.user.id, limit, skip)
        serializer = TransactionSerializer(transactions, many=True)
        return Response({'transactions': serializer.data})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== WATER METER ROUTES ====================

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def add_meter(request):
    try:
        serializer = AddMeterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(serializer.validated_data['userId'])
        device_id = serializer.validated_data['deviceId']
        device_name = serializer.validated_data.get('deviceName', '')
        meter_address = serializer.validated_data.get('meterAddress', '')
        meter_type = serializer.validated_data.get('meterType', '')

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        if WaterMeter.objects.filter(user=user, device_id=device_id).exists():
            return Response({'error': 'Meter already added'}, status=status.HTTP_400_BAD_REQUEST)

        meter = WaterMeter.objects.create(
            user=user,
            device_id=device_id,
            device_name=device_name,
            meter_address=meter_address,
            meter_type=meter_type
        )

        meters = WaterMeter.objects.filter(user=user)
        meters_serializer = WaterMeterSerializer(meters, many=True)

        return Response({
            'message': 'Water meter added successfully',
            'meters': meters_serializer.data
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def record_usage(request):
    # --- Begin adaptation for flat device payload ---
    data = request.data.copy()  # make mutable copy

    # If userId is missing but deviceId is present, look up user from the device
    if 'userId' not in data and 'deviceId' in data:
        try:
            meter = WaterMeter.objects.get(device_id=data['deviceId'])
            data['userId'] = meter.user.id
        except WaterMeter.DoesNotExist:
            return Response(
                {'error': 'Device not registered to any user'},
                status=status.HTTP_404_NOT_FOUND
            )

    # If reading object is missing, construct it from flat fields
    if 'reading' not in data:
        reading = {}
        # Map snake_case fields from device to camelCase expected by the view
        field_mapping = {
            'reading_accumulated_usage': 'accumulatedUsage',
            'reading_surplus_variables': 'surplusVariables',
            'reading_total_purchase_variables': 'totalPurchaseVariables',
            'reading_purchase_times': 'purchaseTimes',
            'reading_valve_status': 'valveStatus',
            'reading_battery_status': 'batteryStatus',
            'device_name': 'deviceName',
            'meter_address': 'meterAddress',
        }
        for device_field, view_field in field_mapping.items():
            if device_field in data:
                reading[view_field] = data[device_field]

        data['reading'] = reading
    # --- End adaptation ---

    # Now proceed with the original validation and logic
    serializer = RecordUsageSerializer(data=data)
    if not serializer.is_valid():
        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    user_id = str(serializer.validated_data['userId'])
    device_id = serializer.validated_data['deviceId']
    reading = serializer.validated_data['reading']

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

    # Get the last recorded usage for this device
    last_log = WaterUsageLog.objects.filter(user=user, device_id=device_id).order_by('-created_at').first()

    # Convert accumulated usage to float (it arrives as string from device)
    try:
        current_reading = float(reading.get('accumulatedUsage', 0))
    except (TypeError, ValueError):
        current_reading = 0.0

    if last_log:
        try:
            last_reading = float(last_log.reading_accumulated_usage)
        except (TypeError, ValueError):
            last_reading = 0.0
        liters_consumed = current_reading - last_reading
    else:
        # First reading: no consumption yet, or you could use current_reading if needed
        liters_consumed = 0.0

    # Ensure consumption is not negative (shouldn't happen, but safeguard)
    if liters_consumed < 0:
        liters_consumed = 0.0

    cost_breakdown = PricingService.calculate_cost(user, liters_consumed)

    balance_before_deduction = user.wallet_balance
    print(f'[DEBUG] User {user_id} wallet BEFORE deduction: ₹{balance_before_deduction}')
    print(f'[DEBUG] Cost to deduct: ₹{cost_breakdown["totalCost"]} for {liters_consumed}L')

    payment_result = wallet_service.deduct_for_water_payment(user_id, cost_breakdown['totalCost'], {
        'deviceId': device_id,
        'deviceName': reading.get('deviceName', 'Water Meter'),
        'litersConsumed': liters_consumed,
        'pricePerHundredLiters': float(user.pricing_plan_ordinary_rate),
        'readingDate': timezone.now()
    })

    print(f'[DEBUG] User {user_id} wallet AFTER deduction: ₹{payment_result["user"].wallet_balance}')
    print(f'[DEBUG] Deduction successful: ₹{balance_before_deduction} -> ₹{payment_result["user"].wallet_balance}')

    usage_log = WaterUsageLog.objects.create(
        user=user,
        device_id=device_id,
        device_name=reading.get('deviceName', ''),
        meter_address=reading.get('meterAddress', ''),
        reading_accumulated_usage=Decimal(str(reading.get('accumulatedUsage', 0))),
        reading_surplus_variables=Decimal(str(reading.get('surplusVariables', 0))),
        reading_total_purchase_variables=Decimal(str(reading.get('totalPurchaseVariables', 0))),
        reading_purchase_times=reading.get('purchaseTimes', 0),
        reading_valve_status=reading.get('valveStatus', ''),
        reading_battery_status=reading.get('batteryStatus', ''),
        reading_timestamp=timezone.now(),
        usage_liters=Decimal(str(liters_consumed)),
        usage_cost=Decimal(str(cost_breakdown['totalCost'])),
        usage_price_per_hundred_liters=user.pricing_plan_ordinary_rate,
        paid_from='wallet',
        transaction=payment_result['transaction']
    )

    try:
        meter = WaterMeter.objects.get(device_id=device_id)
        meter.last_reading = Decimal(str(reading.get('accumulatedUsage', 0)))
        meter.last_sync = timezone.now()
        meter.save()
    except WaterMeter.DoesNotExist:
        pass

    send_usage_update(user_id, {
        'device_id': device_id,
        'total_usage': float(reading.get('accumulatedUsage', 0)),
        'liters_consumed': float(liters_consumed),
        'cost': float(cost_breakdown['totalCost']),
        'balance': float(payment_result['user'].wallet_balance)
    })

    usage_serializer = WaterUsageLogSerializer(usage_log)

    return Response({
        'message': 'Water usage recorded and payment processed',
        'usageLog': usage_serializer.data,
        'costBreakdown': cost_breakdown,
        'remainingBalance': float(payment_result['user'].wallet_balance)
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def get_usage(request, user_id):
    try:
        device_id = request.GET.get('deviceId')
        limit = int(request.GET.get('limit', 20))
        skip = int(request.GET.get('skip', 0))

        query = {'user_id': user_id}
        if device_id:
            query['device_id'] = device_id

        usage_logs = WaterUsageLog.objects.filter(**query).order_by('-created_at')[skip:skip + limit]
        serializer = WaterUsageLogSerializer(usage_logs, many=True)

        return Response({'usageLogs': serializer.data})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== PRICING ROUTES ====================

@api_view(['PUT'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def update_pricing(request):
    try:
        serializer = UpdatePricingPlanSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(serializer.validated_data['userId'])
        pricing_plan = serializer.validated_data['pricingPlan']

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        user.pricing_plan_type = pricing_plan.get('type', 'ordinary')
        user.pricing_plan_ordinary_rate = Decimal(str(pricing_plan.get('ordinaryRate', 10.00)))
        user.save()

        return Response({
            'message': 'Pricing plan updated successfully',
            'pricingPlan': {
                'type': user.pricing_plan_type,
                'ordinaryRate': float(user.pricing_plan_ordinary_rate)
            }
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def calculate_cost(request):
    try:
        serializer = CalculateCostSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(serializer.validated_data['userId'])
        liters = float(serializer.validated_data['liters'])

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        cost_breakdown = pricing_service.calculate_cost(user, liters)

        return Response({'costBreakdown': cost_breakdown})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== WATER PURCHASE ROUTES (PREPAID) ====================

@api_view(['POST'])
@permission_classes([AllowAny])
def purchase_water(request):
    try:
        serializer = PurchaseWaterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(serializer.validated_data['userId'])
        amount = float(serializer.validated_data['amount'])
        order_id = serializer.validated_data.get('orderId')
        payment_id = serializer.validated_data.get('paymentId')
        signature = serializer.validated_data.get('signature')

        if not order_id or not payment_id or not signature:
            print(f'[WaterPurchase] No payment details provided, using wallet for user {user_id}, amount ₹{amount}')
            result = water_purchase_service.purchase_water_via_wallet(user_id, amount)
            transaction_serializer = TransactionSerializer(result['transaction'])
            return Response({
                'message': 'Water purchased successfully via wallet',
                'liters_purchased': result['liters_purchased'],
                'water_balance': result['water_balance'],
                'wallet_balance': result['wallet_balance'],
                'transaction': transaction_serializer.data
            })

        is_valid = razorpay_service.verify_payment_signature(order_id, payment_id, signature)

        if not is_valid:
            user = User.objects.get(id=user_id)
            Transaction.objects.create(
                user=user,
                type='water_purchase',
                amount=Decimal(str(amount)),
                status='failed',
                razorpay_order_id=order_id,
                razorpay_payment_id=payment_id,
                description='Water purchase payment verification failed'
            )
            return Response({'error': 'Invalid payment signature'}, status=status.HTTP_400_BAD_REQUEST)

        result = water_purchase_service.purchase_water(user_id, amount, {
            'orderId': order_id,
            'paymentId': payment_id,
            'signature': signature
        })

        transaction_serializer = TransactionSerializer(result['transaction'])

        return Response({
            'message': 'Water purchased successfully',
            'liters_purchased': result['liters_purchased'],
            'water_balance': result['water_balance'],
            'transaction': transaction_serializer.data
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_water_balance(request, user_id):
    try:
        balance_info = water_purchase_service.get_water_balance(user_id)
        return Response(balance_info)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def calculate_liters(request):
    try:
        serializer = CalculateLitersSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(serializer.validated_data['userId'])
        amount = float(serializer.validated_data['amount'])

        calculation = water_purchase_service.calculate_liters_for_amount(user_id, amount)
        return Response(calculation)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_purchase_history(request, user_id):
    try:
        limit = int(request.GET.get('limit', 20))
        skip = int(request.GET.get('skip', 0))
        purchases = water_purchase_service.get_purchase_history(user_id, limit, skip)
        serializer = TransactionSerializer(purchases, many=True)
        return Response({'purchases': serializer.data})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== HEALTH CHECK ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return Response({
        'status': 'OK',
        'timestamp': timezone.now().isoformat(),
        'environment': getattr(settings, 'ENVIRONMENT', 'development')
    })


# ==================== METER ROUTES (CRITICAL FIXES) ====================

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_user_meters(request):
    try:
        meters = WaterMeter.objects.filter(user=request.user)
        serializer = WaterMeterSerializer(meters, many=True)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_all_meters(request):
    try:
        if request.user.is_staff:
            meters = WaterMeter.objects.all()
        elif request.user.is_authenticated:
            meters = WaterMeter.objects.filter(user=request.user)
        else:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
        serializer = WaterMeterSerializer(meters, many=True)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_devices(request):
    try:
        meters = WaterMeter.objects.filter(user=request.user)
        serializer = WaterMeterSerializer(meters, many=True)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_water_meters(request):
    try:
        meters = WaterMeter.objects.filter(user=request.user)
        serializer = WaterMeterSerializer(meters, many=True)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== NEW METERING API ENDPOINTS ====================

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def sync_meter(request, device_id):
    """
    GET /api/metering/api/sync-meter/<device_id>/
    Returns the latest meter reading and sync status.
    """
    try:
        meter = WaterMeter.objects.get(device_id=device_id, user=request.user)
    except WaterMeter.DoesNotExist:
        return Response({'error': 'Meter not found'}, status=status.HTTP_404_NOT_FOUND)

    latest_log = WaterUsageLog.objects.filter(device_id=device_id).order_by('-created_at').first()

    data = {
        "meterId": device_id,
        "status": "synced",
        "lastSync": latest_log.created_at.isoformat() if latest_log else None,
        "reading": float(latest_log.reading_accumulated_usage) if latest_log else 0.0,
    }
    return Response(data)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_meter_stats(request, device_id):
    """
    GET /api/metering/api/get-meter-stats/<device_id>/
    Returns usage statistics for the meter.
    """
    try:
        meter = WaterMeter.objects.get(device_id=device_id, user=request.user)
    except WaterMeter.DoesNotExist:
        return Response({'error': 'Meter not found'}, status=status.HTTP_404_NOT_FOUND)

    logs = WaterUsageLog.objects.filter(device_id=device_id)

    first_log = logs.order_by('created_at').first()
    last_log = logs.order_by('-created_at').first()
    total_usage = 0.0
    if first_log and last_log:
        total_usage = float(last_log.reading_accumulated_usage - first_log.reading_accumulated_usage)

    thirty_days_ago = timezone.now() - timedelta(days=30)
    monthly_logs = logs.filter(created_at__gte=thirty_days_ago)
    monthly_usage = monthly_logs.aggregate(total=Sum('usage_liters'))['total'] or 0.0

    days = (timezone.now() - thirty_days_ago).days or 1
    daily_avg = monthly_usage / days

    data = {
        "meterId": device_id,
        "totalUsage": float(total_usage),
        "monthlyUsage": float(monthly_usage),
        "dailyAverage": float(daily_avg),
        "lastReading": last_log.created_at.isoformat() if last_log else None,
    }
    return Response(data)