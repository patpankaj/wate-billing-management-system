from django.core.management.base import BaseCommand
from django.db import connections
from django.utils import timezone

class Command(BaseCommand):
    help = 'Clean up idle database connections'

    def handle(self, *args, **options):
        self.stdout.write('Cleaning up database connections...')
        
        # Close all connections
        for conn in connections.all():
            try:
                if conn.connection is not None:
                    conn.close_if_unusable_or_obsolete()
                    self.stdout.write(f'Cleaned connection: {conn.alias}')
            except Exception as e:
                self.stdout.write(f'Error cleaning connection {conn.alias}: {e}')
        
        self.stdout.write(self.style.SUCCESS('Database connections cleaned successfully'))