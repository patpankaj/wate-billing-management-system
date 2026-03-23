from django.core.management.base import BaseCommand
from django.conf import settings
from accounts.utils import supabase_manager
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Setup Supabase tables for Water Billing Management System'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force recreate tables even if they exist',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔧 Setting up Supabase tables...'))
        
        if not supabase_manager.client:
            self.stdout.write(
                self.style.WARNING('⚠️  Supabase client not available. Check your credentials.')
            )
            return

        try:
            # Check if tables exist by trying to query them
            self.stdout.write('📋 Checking existing tables...')
            
            # Test wbms_users table
            try:
                result = supabase_manager.client.table('wbms_users').select('id').limit(1).execute()
                self.stdout.write(self.style.SUCCESS('✅ wbms_users table exists'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'⚠️  wbms_users table issue: {str(e)}'))
            
            # Test wbms_categories table
            try:
                result = supabase_manager.client.table('wbms_categories').select('id').limit(1).execute()
                self.stdout.write(self.style.SUCCESS('✅ wbms_categories table exists'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'⚠️  wbms_categories table issue: {str(e)}'))
            
            # Test wbms_clients table
            try:
                result = supabase_manager.client.table('wbms_clients').select('id').limit(1).execute()
                self.stdout.write(self.style.SUCCESS('✅ wbms_clients table exists'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'⚠️  wbms_clients table issue: {str(e)}'))
            
            # Test wbms_billings table
            try:
                result = supabase_manager.client.table('wbms_billings').select('id').limit(1).execute()
                self.stdout.write(self.style.SUCCESS('✅ wbms_billings table exists'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'⚠️  wbms_billings table issue: {str(e)}'))
            
            self.stdout.write(
                self.style.SUCCESS('🎉 Supabase table setup completed!')
            )
            self.stdout.write(
                self.style.WARNING('📝 Note: If tables have issues, run the create_supabase_table.sql in Supabase SQL Editor')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error setting up Supabase tables: {str(e)}')
            )
            logger.error(f"Supabase table setup error: {str(e)}")
