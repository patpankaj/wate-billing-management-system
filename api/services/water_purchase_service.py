from decimal import Decimal
from django.db import transaction as db_transaction
from accounts.models import User
from metering.models import Transaction


class WaterPurchaseService:
    @db_transaction.atomic
    def purchase_water(self, user_id, amount_paid, payment_details=None):
        """
        Purchase water with money - converts payment to water liters

        Args:
            user_id (str): User ID
            amount_paid (Decimal/float): Amount paid in INR
            payment_details (dict): Payment details from Razorpay

        Returns:
            dict: Updated user, transaction, and liters purchased
        """
        if payment_details is None:
            payment_details = {}

        try:
            user = User.objects.get(id=user_id)

            # Calculate liters based on user's pricing plan
            # Formula: liters = (amount_paid / price_per_100L) * 100
            price_per_100L = user.pricing_plan_ordinary_rate
            liters_purchased = (Decimal(str(amount_paid)) / price_per_100L) * Decimal('100')

            water_balance_before = user.water_balance
            user.water_balance += liters_purchased
            user.save()

            # Create transaction record
            transaction = Transaction.objects.create(
                user=user,
                type='water_purchase',
                amount=Decimal(str(amount_paid)),
                status='success',
                payment_method='razorpay',
                razorpay_order_id=payment_details.get('orderId'),
                razorpay_payment_id=payment_details.get('paymentId'),
                razorpay_signature=payment_details.get('signature'),
                water_liters_purchased=liters_purchased,
                water_balance_before=water_balance_before,
                water_balance_after=user.water_balance,
                description=f'Purchased {float(liters_purchased):.2f}L of water for ₹{float(amount_paid):.2f}',
                metadata=payment_details.get('metadata', {})
            )

            print(f'[WaterPurchase] User {user_id} purchased {float(liters_purchased):.2f}L for ₹{float(amount_paid):.2f}. New balance: {float(user.water_balance):.2f}L')

            return {
                'user': user,
                'transaction': transaction,
                'liters_purchased': float(liters_purchased),
                'water_balance': float(user.water_balance)
            }
        except User.DoesNotExist:
            raise Exception('User not found')
        except Exception as e:
            print(f'[WaterPurchase] Error purchasing water: {e}')
            raise

    @db_transaction.atomic
    def purchase_water_via_wallet(self, user_id, amount_paid):
        """
        Purchase water using Wallet Balance (no external payment)

        Args:
            user_id (str): User ID
            amount_paid (Decimal/float): Amount to deduct from wallet

        Returns:
            dict: Updated user, transaction, and liters purchased
        """
        try:
            user = User.objects.get(id=user_id)
            amount_decimal = Decimal(str(amount_paid))

            # Check wallet balance
            if user.wallet_balance < amount_decimal:
                raise Exception(f'Insufficient wallet balance. Available: ₹{float(user.wallet_balance):.2f}, Required: ₹{float(amount_paid):.2f}')

            # Deduct from wallet
            balance_before_wallet = user.wallet_balance
            user.wallet_balance -= amount_decimal
            
            # Calculate liters
            price_per_100L = user.pricing_plan_ordinary_rate
            liters_purchased = (amount_decimal / price_per_100L) * Decimal('100')

            # Add to water balance
            water_balance_before = user.water_balance
            user.water_balance += liters_purchased
            
            user.save()

            # Create transaction record
            transaction = Transaction.objects.create(
                user=user,
                type='water_purchase',
                amount=amount_decimal,
                status='success',
                payment_method='wallet',
                water_liters_purchased=liters_purchased,
                water_balance_before=water_balance_before,
                water_balance_after=user.water_balance,
                balance_before=balance_before_wallet,
                balance_after=user.wallet_balance,
                description=f'Purchased {float(liters_purchased):.2f}L via Wallet for ₹{float(amount_decimal):.2f}'
            )

            print(f'[WaterPurchase] User {user_id} purchased {float(liters_purchased):.2f}L via Wallet. New Water Bal: {float(user.water_balance):.2f}L')

            return {
                'user': user,
                'transaction': transaction,
                'liters_purchased': float(liters_purchased),
                'water_balance': float(user.water_balance),
                'wallet_balance': float(user.wallet_balance)
            }
        except User.DoesNotExist:
            raise Exception('User not found')
        except Exception as e:
            print(f'[WaterPurchase] Error purchasing via wallet: {e}')
            raise

    @db_transaction.atomic
    def consume_water(self, user_id, liters_consumed, usage_details=None):
        """
        Consume water from prepaid balance

        Args:
            user_id (str): User ID
            liters_consumed (Decimal/float): Liters consumed
            usage_details (dict): Usage details

        Returns:
            dict: Updated user and transaction
        """
        if usage_details is None:
            usage_details = {}

        try:
            user = User.objects.get(id=user_id)

            liters_consumed_decimal = Decimal(str(liters_consumed))

            # Check if user has enough water balance
            if user.water_balance < liters_consumed_decimal:
                raise Exception(f'Insufficient water balance. Available: {float(user.water_balance):.2f}L, Required: {float(liters_consumed):.2f}L')

            water_balance_before = user.water_balance
            user.water_balance -= liters_consumed_decimal
            user.save()

            # Calculate cost for reference
            cost = (liters_consumed_decimal / Decimal('100')) * user.pricing_plan_ordinary_rate

            # Create transaction record
            transaction = Transaction.objects.create(
                user=user,
                type='water_payment',
                amount=cost,
                status='success',
                payment_method='prepaid',
                water_device_id=usage_details.get('deviceId'),
                water_device_name=usage_details.get('deviceName'),
                water_liters_consumed=liters_consumed_decimal,
                water_price_per_hundred_liters=user.pricing_plan_ordinary_rate,
                water_reading_date=usage_details.get('readingDate'),
                water_balance_before=water_balance_before,
                water_balance_after=user.water_balance,
                description=f'Consumed {float(liters_consumed):.2f}L of water (value: ₹{float(cost):.2f})'
            )

            print(f'[WaterConsumption] User {user_id} consumed {float(liters_consumed):.2f}L. New balance: {float(user.water_balance):.2f}L')

            return {
                'user': user,
                'transaction': transaction,
                'remaining_balance': float(user.water_balance)
            }
        except User.DoesNotExist:
            raise Exception('User not found')
        except Exception as e:
            print(f'[WaterConsumption] Error consuming water: {e}')
            raise

    def get_water_balance(self, user_id):
        """
        Get user's water balance in liters

        Args:
            user_id (str): User ID

        Returns:
            dict: Water balance details
        """
        try:
            user = User.objects.get(id=user_id)

            # Calculate monetary value of remaining water
            water_value = (user.water_balance / Decimal('100')) * user.pricing_plan_ordinary_rate

            return {
                'water_balance_liters': float(user.water_balance),
                'water_balance_value': float(water_value),
                'price_per_100L': float(user.pricing_plan_ordinary_rate),
                'currency': user.wallet_currency
            }
        except User.DoesNotExist:
            raise Exception('User not found')
        except Exception as e:
            print(f'[WaterBalance] Error getting water balance: {e}')
            raise

    def get_purchase_history(self, user_id, limit=20, skip=0):
        """
        Get water purchase history

        Args:
            user_id (str): User ID
            limit (int): Number of records to fetch
            skip (int): Number of records to skip

        Returns:
            QuerySet: Purchase transaction list
        """
        try:
            transactions = Transaction.objects.filter(
                user_id=user_id,
                type='water_purchase'
            ).order_by('-created_at')[skip:skip + limit]
            return transactions
        except Exception as e:
            print(f'[WaterPurchase] Error getting purchase history: {e}')
            raise

    def calculate_liters_for_amount(self, user_id, amount):
        """
        Calculate how many liters can be purchased for a given amount

        Args:
            user_id (str): User ID
            amount (Decimal/float): Amount in INR

        Returns:
            dict: Calculation details
        """
        try:
            user = User.objects.get(id=user_id)
            price_per_100L = user.pricing_plan_ordinary_rate
            liters = (Decimal(str(amount)) / price_per_100L) * Decimal('100')

            return {
                'amount': float(amount),
                'liters': float(liters),
                'price_per_100L': float(price_per_100L),
                'currency': user.wallet_currency
            }
        except User.DoesNotExist:
            raise Exception('User not found')
        except Exception as e:
            print(f'[WaterPurchase] Error calculating liters: {e}')
            raise
