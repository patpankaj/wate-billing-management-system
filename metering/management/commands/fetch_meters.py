from django.core.management.base import BaseCommand
from metering.tasks import fetch_meter_readings

class Command(BaseCommand):
    help = 'Fetches water meter readings from the Smart Meter API and generates billing'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting meter reading fetch...'))
        fetch_meter_readings()
        self.stdout.write(self.style.SUCCESS('Successfully fetched meter readings and processed billing'))
