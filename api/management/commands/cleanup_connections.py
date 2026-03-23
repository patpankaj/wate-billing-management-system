"""
Management command to clean up database connections.
Useful for resolving "max clients reached" errors with Supabase.
"""

from django.core.management.base import BaseCommand
from django.db import connections
from django.db.utils import OperationalError
import time
from django.conf import settings


class Command(BaseCommand):
    help = 'Clean up idle database connections to prevent "max clients reached" errors'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force close all connections immediately',
        )
        parser.add_argument(
            '--wait',
            type=int,
            default=0,
            help='Wait seconds before running cleanup',
        )
    
    def handle(self, *args, **options):
        force = options['force']
        wait_time = options['wait']
        
        if wait_time > 0:
            self.stdout.write(f'Waiting {wait_time} seconds before cleanup...')
            time.sleep(wait_time)
        
        self.stdout.write('Starting database connection cleanup...')
        
        cleaned_count = 0
        error_count = 0
        
        # Close all database connections
        for alias in connections:
            connection = connections[alias]
            try:
                # Check if connection exists and is open
                if connection.connection is not None:
                    if force:
                        # Force close the connection
                        connection.close()
                        self.stdout.write(
                            self.style.SUCCESS(f'Force closed connection: {alias}')
                        )
                    else:
                        # Use Django's built-in cleanup
                        connection.close_if_unusable_or_obsolete()
                        self.stdout.write(
                            self.style.SUCCESS(f'Cleaned connection: {alias}')
                        )
                    cleaned_count += 1
                else:
                    self.stdout.write(f'Connection {alias} already closed')
                    
            except OperationalError as e:
                self.stdout.write(
                    self.style.WARNING(f'Operational error on {alias}: {e}')
                )
                error_count += 1
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Unexpected error on {alias}: {e}')
                )
                error_count += 1
        
        # Also clean up any stale PostgreSQL connections
        try:
            from django.db import connection as default_connection
            if default_connection.connection:
                # Execute a clean-up query
                with default_connection.cursor() as cursor:
                    cursor.execute("""
                        SELECT pg_terminate_backend(pid) 
                        FROM pg_stat_activity 
                        WHERE datname = %s 
                        AND pid <> pg_backend_pid()
                        AND state = 'idle'
                        AND state_change < NOW() - INTERVAL '5 minutes';
                    """, [settings.DATABASES['default']['NAME']])
                    stale_count = cursor.rowcount
                    
                    if stale_count > 0:
                        self.stdout.write(
                            self.style.SUCCESS(f'Terminated {stale_count} idle PostgreSQL connections')
                        )
                        cleaned_count += stale_count
                        
        except Exception as e:
            self.stdout.write(
                self.style.WARNING(f'Could not clean PostgreSQL idle connections: {e}')
            )
        
        summary_msg = f"""
Cleanup Summary:
----------------
Total connections cleaned: {cleaned_count}
Errors encountered: {error_count}
"""
        
        self.stdout.write(self.style.SUCCESS(summary_msg))
        
        if cleaned_count > 0 or force:
            self.stdout.write(self.style.SUCCESS(
                '✓ Database connections cleaned successfully. '
                'Restart your Django server for best results.'
            ))
        else:
            self.stdout.write(
                'No connections needed cleaning. '
                'All connections are properly managed.'
            )


class CommandQuick(BaseCommand):
    """Quick alternative with less output"""
    help = 'Quick database connection cleanup'
    
    def handle(self, *args, **options):
        self.stdout.write('Quick connection cleanup...')
        
        try:
            # Simple cleanup
            from django.db import connections
            
            for conn in connections.all():
                try:
                    conn.close_if_unusable_or_obsolete()
                except:
                    pass
            
            self.stdout.write(self.style.SUCCESS(
                'Quick cleanup completed. Run with --force for thorough cleanup.'
            ))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {e}'))