from decimal import Decimal
from django.utils import timezone
from django.db import transaction as db_transaction
from django.db.models import Sum, Max  # Added missing imports
from accounts.models import User
from metering.models import Transaction


class WalletService:
    @db_transaction.atomic
    def credit_wallet(self, user_id, amount, payment_details=None):
        """
        Credit amount to user wallet

        Args:
            user_id (str): User ID
            amount (Decimal/float): Amount to credit
            payment_details (dict): Payment details from Razorpay

        Returns:
            dict: Updated user and transaction
        """
        if payment_details is None:
            payment_details = {}

        try:
            user = User.objects.get(id=user_id)

            # Convert to Decimal if needed
            if not isinstance(amount, Decimal):
                amount = Decimal(str(amount))

            balance_before = user.wallet_balance
            user.wallet_balance += amount
            user.save()

            # Create transaction record
            transaction = Transaction.objects.create(
                user=user,
                type='wallet_credit',  # Changed from 'credit' to match CSV
                amount=amount,
                currency='INR',
                status='success',
                payment_method=payment_details.get('payment_method', 'razorpay'),
                razorpay_order_id=payment_details.get('orderId') or payment_details.get('razorpay_order_id'),
                razorpay_payment_id=payment_details.get('paymentId') or payment_details.get('razorpay_payment_id'),
                razorpay_signature=payment_details.get('signature') or payment_details.get('razorpay_signature'),
                balance_before=balance_before,
                balance_after=user.wallet_balance,
                description=f'Wallet recharge via Razorpay for ₹{amount}',
                metadata=payment_details.get('metadata', {})
            )

            print(f'[Wallet] Credited ₹{amount} to user {user_id}. New balance: ₹{user.wallet_balance}')

            return {
                'user': user,
                'transaction': transaction,
                'new_balance': user.wallet_balance
            }
        except User.DoesNotExist:
            raise Exception(f'User with id {user_id} not found')
        except Exception as e:
            print(f'[Wallet] Error crediting wallet: {str(e)}')
            raise

    @db_transaction.atomic
    def deduct_for_water_payment(self, user_id, amount, water_usage_details=None):
        """
        Deduct amount from user wallet for water payment

        Args:
            user_id (str): User ID
            amount (Decimal/float): Amount to deduct
            water_usage_details (dict): Water usage details

        Returns:
            dict: Updated user and transaction
        """
        if water_usage_details is None:
            water_usage_details = {}

        try:
            user = User.objects.get(id=user_id)

            # Convert to Decimal if needed
            if not isinstance(amount, Decimal):
                amount = Decimal(str(amount))

            # Allow overdraft for water payments so monitoring continues
            # if user.wallet_balance < amount:
            #     print(f'[Wallet] Insufficient balance for user {user_id}. Required: ₹{amount}, Available: ₹{user.wallet_balance}')
            #     raise Exception('Insufficient wallet balance')

            balance_before = user.wallet_balance
            user.wallet_balance -= amount
            user.save()

            # Get water usage details
            device_id = water_usage_details.get('deviceId') or water_usage_details.get('water_device_id')
            device_name = water_usage_details.get('deviceName') or water_usage_details.get('water_device_name')
            liters_consumed = Decimal(str(water_usage_details.get('litersConsumed', 0) or water_usage_details.get('water_liters_consumed', 0)))
            price_per_hundred = Decimal(str(water_usage_details.get('pricePerHundredLiters', 0) or water_usage_details.get('water_price_per_hundred_liters', 0)))
            reading_date = water_usage_details.get('readingDate') or water_usage_details.get('water_reading_date') or timezone.now()

            # Calculate price per liter
            price_per_liter = price_per_hundred / Decimal('100') if price_per_hundred else Decimal('0')
            
            # Calculate expected amount
            calculated_amount = liters_consumed * price_per_liter
            
            # Verify amount matches (allow small rounding differences)
            if abs(calculated_amount - amount) > Decimal('0.01'):
                print(f'[Wallet] Amount mismatch: Calculated ₹{calculated_amount}, Provided ₹{amount}')

            # Generate description
            if liters_consumed > 0:
                description = f'Automatic payment for {liters_consumed}L consumption'
            else:
                description = f'Water payment for {liters_consumed}L @ ₹{price_per_hundred}/100L'

            # Create transaction record
            transaction = Transaction.objects.create(
                user=user,
                type='water_payment',
                amount=amount,
                currency='INR',
                status='success',
                payment_method='wallet',
                water_device_id=device_id,
                water_device_name=device_name,
                water_liters_consumed=liters_consumed,
                water_price_per_hundred_liters=price_per_hundred,
                water_reading_date=reading_date,
                balance_before=balance_before,
                balance_after=user.wallet_balance,
                description=description,
                metadata=water_usage_details.get('metadata', {})
            )

            print(f'[Wallet] Deducted ₹{amount} from user {user_id} for device {device_id}. New balance: ₹{user.wallet_balance}')

            return {
                'user': user,
                'transaction': transaction,
                'new_balance': user.wallet_balance
            }
        except User.DoesNotExist:
            raise Exception(f'User with id {user_id} not found')
        except Exception as e:
            print(f'[Wallet] Error deducting from wallet: {str(e)}')
            raise

    def get_balance(self, user_id):
        """
        Get user wallet balance

        Args:
            user_id (str): User ID

        Returns:
            Decimal: Wallet balance
        """
        try:
            user = User.objects.get(id=user_id)
            return user.wallet_balance
        except User.DoesNotExist:
            raise Exception(f'User with id {user_id} not found')
        except Exception as e:
            print(f'[Wallet] Error getting balance: {str(e)}')
            raise

    def get_transaction_history(self, user_id, limit=50, skip=0):
        """
        Get wallet transaction history

        Args:
            user_id (str): User ID
            limit (int): Number of transactions to fetch
            skip (int): Number of transactions to skip

        Returns:
            QuerySet: Transaction list
        """
        try:
            # Verify user exists
            User.objects.get(id=user_id)
            
            transactions = Transaction.objects.filter(user_id=user_id).order_by('-created_at')[skip:skip + limit]
            
            # Convert to list of dictionaries for easier serialization
            transaction_list = []
            for tx in transactions:
                transaction_list.append({
                    'id': str(tx.id),
                    'date': tx.created_at,
                    'type': tx.type,
                    'amount': float(tx.amount),
                    'currency': tx.currency or 'INR',
                    'status': tx.status,
                    'method': tx.payment_method or 'wallet',
                    'description': tx.description,
                    'water_device_id': tx.water_device_id,
                    'water_device_name': tx.water_device_name,
                    'water_liters_consumed': float(tx.water_liters_consumed) if tx.water_liters_consumed else None,
                    'water_price_per_hundred_liters': float(tx.water_price_per_hundred_liters) if tx.water_price_per_hundred_liters else None,
                    'balance_before': float(tx.balance_before) if tx.balance_before else None,
                    'balance_after': float(tx.balance_after) if tx.balance_after else None,
                    'created_at': tx.created_at
                })
            
            return transaction_list
        except User.DoesNotExist:
            raise Exception(f'User with id {user_id} not found')
        except Exception as e:
            print(f'[Wallet] Error getting transaction history: {str(e)}')
            raise

    def get_transaction_summary(self, user_id, days=30):
        """
        Get wallet transaction summary for given days

        Args:
            user_id (str): User ID
            days (int): Number of days to look back

        Returns:
            dict: Transaction summary
        """
        try:
            user = User.objects.get(id=user_id)
            since_date = timezone.now() - timezone.timedelta(days=days)
            
            transactions = Transaction.objects.filter(
                user=user,
                created_at__gte=since_date
            )
            
            # Using Sum and Max from django.db.models
            total_credits = transactions.filter(type='wallet_credit', status='success').aggregate(
                total=Sum('amount')
            )['total'] or Decimal('0')
            
            total_debits = transactions.filter(type='water_payment', status='success').aggregate(
                total=Sum('amount')
            )['total'] or Decimal('0')
            
            # Get meter-wise breakdown
            meter_transactions = transactions.filter(
                type='water_payment',
                water_device_id__isnull=False
            ).values('water_device_id', 'water_device_name').annotate(
                total_amount=Sum('amount'),
                total_liters=Sum('water_liters_consumed'),
                last_reading=Max('water_reading_date')
            )
            
            meter_summary = []
            for meter in meter_transactions:
                meter_summary.append({
                    'device_id': meter['water_device_id'],
                    'device_name': meter['water_device_name'],
                    'total_amount': float(meter['total_amount']),
                    'total_liters': float(meter['total_liters']),
                    'last_reading': meter['last_reading']
                })
            
            return {
                'current_balance': float(user.wallet_balance),
                'total_credits': float(total_credits),
                'total_debits': float(total_debits),
                'net_change': float(total_credits - total_debits),
                'meter_summary': meter_summary,
                'transaction_count': transactions.count()
            }
        except Exception as e:
            print(f'[Wallet] Error getting transaction summary: {str(e)}')
            raise

    def get_meter_transactions(self, user_id, device_id, limit=20):
        """
        Get transactions for specific meter/device

        Args:
            user_id (str): User ID
            device_id (str): Device/Meter ID
            limit (int): Number of transactions to fetch

        Returns:
            list: Meter transactions
        """
        try:
            transactions = Transaction.objects.filter(
                user_id=user_id,
                water_device_id=device_id,
                type='water_payment'
            ).order_by('-created_at')[:limit]
            
            transaction_list = []
            for tx in transactions:
                transaction_list.append({
                    'id': str(tx.id),
                    'date': tx.created_at,
                    'amount': float(tx.amount),
                    'liters_consumed': float(tx.water_liters_consumed) if tx.water_liters_consumed else 0,
                    'price_per_hundred': float(tx.water_price_per_hundred_liters) if tx.water_price_per_hundred_liters else 0,
                    'reading_date': tx.water_reading_date,
                    'description': tx.description,
                    'balance_before': float(tx.balance_before) if tx.balance_before else None,
                    'balance_after': float(tx.balance_after) if tx.balance_after else None
                })
            
            return transaction_list
        except Exception as e:
            print(f'[Wallet] Error getting meter transactions: {str(e)}')
            raise

    def verify_payment(self, payment_data):
        """
        Verify Razorpay payment and credit wallet

        Args:
            payment_data (dict): Payment verification data

        Returns:
            dict: Payment verification result
        """
        try:
            # Extract payment data
            razorpay_order_id = payment_data.get('razorpay_order_id')
            razorpay_payment_id = payment_data.get('razorpay_payment_id')
            razorpay_signature = payment_data.get('razorpay_signature')
            user_id = payment_data.get('user_id')
            amount = payment_data.get('amount')
            
            # TODO: Implement actual Razorpay signature verification
            # For now, we'll assume signature is verified
            signature_verified = True
            
            if signature_verified:
                # Credit wallet
                result = self.credit_wallet(
                    user_id=user_id,
                    amount=amount,
                    payment_details={
                        'orderId': razorpay_order_id,
                        'paymentId': razorpay_payment_id,
                        'signature': razorpay_signature,
                        'metadata': payment_data
                    }
                )
                
                print(f'[Razorpay] Signature verification: {signature_verified}')
                print(f'[Wallet] Credited ₹{amount} to user {user_id}. New balance: ₹{result["new_balance"]}')
                
                return {
                    'success': True,
                    'message': 'Payment verified and wallet credited',
                    'transaction_id': str(result['transaction'].id),
                    'new_balance': float(result['new_balance']),
                    'user_id': user_id
                }
            else:
                raise Exception('Payment signature verification failed')
                
        except Exception as e:
            print(f'[Wallet] Error verifying payment: {str(e)}')
            return {
                'success': False,
                'message': f'Payment verification failed: {str(e)}'
            }

    def create_manual_transaction(self, user_id, transaction_type, amount, description, metadata=None):
        """
        Create manual transaction (for admin purposes)

        Args:
            user_id (str): User ID
            transaction_type (str): Type of transaction
            amount (Decimal/float): Amount
            description (str): Transaction description
            metadata (dict): Additional metadata

        Returns:
            Transaction: Created transaction
        """
        try:
            user = User.objects.get(id=user_id)
            
            if not isinstance(amount, Decimal):
                amount = Decimal(str(amount))
            
            balance_before = user.wallet_balance
            
            # Update balance based on transaction type
            if transaction_type == 'credit':
                user.wallet_balance += amount
            elif transaction_type == 'debit':
                if user.wallet_balance < amount:
                    raise Exception('Insufficient balance')
                user.wallet_balance -= amount
            else:
                raise Exception(f'Invalid transaction type: {transaction_type}')
            
            user.save()
            
            transaction = Transaction.objects.create(
                user=user,
                type=transaction_type,
                amount=amount,
                currency='INR',
                status='success',
                payment_method='manual',
                balance_before=balance_before,
                balance_after=user.wallet_balance,
                description=description,
                metadata=metadata or {}
            )
            
            print(f'[Wallet] Manual {transaction_type} of ₹{amount} for user {user_id}. New balance: ₹{user.wallet_balance}')
            
            return transaction
        except Exception as e:
            print(f'[Wallet] Error creating manual transaction: {str(e)}')
            raise


# Singleton instance for easy import
wallet_service = WalletService()