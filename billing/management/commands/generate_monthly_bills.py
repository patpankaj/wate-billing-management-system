from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Sum
from datetime import timedelta
from decimal import Decimal
from clients.models import Client
from metering.models import WaterUsageLog
from billing.models import Billing

class Command(BaseCommand):
    help = 'Generate monthly bills for all clients based on usage logs'

    def add_arguments(self, parser):
        parser.add_argument('--month', type=int, help='Month (1-12) to generate bills for')
        parser.add_argument('--year', type=int, help='Year to generate bills for')

    def handle(self, *args, **options):
        now = timezone.now()
        if options['month'] and options['year']:
            month = options['month']
            year = options['year']
        else:
            # Default to previous month
            first_of_this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            last_month_end = first_of_this_month - timedelta(days=1)
            year = last_month_end.year
            month = last_month_end.month

        # Define date range for the month
        start_date = timezone.datetime(year, month, 1, tzinfo=timezone.get_current_timezone())
        if month == 12:
            end_date = timezone.datetime(year+1, 1, 1, tzinfo=timezone.get_current_timezone()) - timedelta(microseconds=1)
        else:
            end_date = timezone.datetime(year, month+1, 1, tzinfo=timezone.get_current_timezone()) - timedelta(microseconds=1)

        self.stdout.write(f"Generating bills for {start_date.strftime('%B %Y')}...")

        clients = Client.objects.filter(status=True)
        bills_created = 0

        for client in clients:
            # Find all usage logs for this client's meter
            logs = WaterUsageLog.objects.filter(
                device_id=client.meter_number,
                created_at__gte=start_date,
                created_at__lte=end_date
            ).order_by('created_at')

            if not logs.exists():
                self.stdout.write(f"No usage for client {client.code} in this period.")
                continue

            # Sum consumption
            total_consumption = logs.aggregate(total=Sum('usage_liters'))['total'] or Decimal('0.00')
            # Get the rate from client's category (or fallback)
            rate = client.category.price_per_cubic_meter if client.category else Decimal('10.00')
            # Convert consumption from liters to cubic meters (1 m³ = 1000 L)
            consumption_m3 = total_consumption / Decimal('1000.0')
            amount = consumption_m3 * rate

            # Check if a billing already exists for this client and month
            existing = Billing.objects.filter(
                client=client,
                billing_month__year=year,
                billing_month__month=month
            ).first()

            if existing:
                self.stdout.write(f"Billing already exists for {client.code} – updating.")
                existing.consumption = total_consumption
                existing.amount = amount
                existing.save()
            else:
                # Create new billing record
                Billing.objects.create(
                    client=client,
                    billing_month=start_date.date(),
                    previous_reading=logs.first().reading_accumulated_usage,
                    current_reading=logs.last().reading_accumulated_usage,
                    consumption=total_consumption,
                    rate_per_cubic_meter=rate,
                    amount=amount,
                    penalty=Decimal('0.00'),
                    total_amount=amount,
                    status='pending',
                    due_date=end_date.date() + timedelta(days=15),
                    created_by=None  # Set to appropriate user if needed
                )
                bills_created += 1

        self.stdout.write(self.style.SUCCESS(f"Done. {bills_created} new bills created."))