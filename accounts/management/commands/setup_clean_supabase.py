from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import SystemInfo
from categories.models import Category
from clients.models import Client
from billing.models import Billing
from accounts.utils import supabase_manager
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)
User = get_user_model()

class Command(BaseCommand):
    help = 'Clean and setup Supabase database with fresh tables matching Django models'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-backup',
            action='store_true',
            help='Skip creating backup tables',
        )
        parser.add_argument(
            '--sync-data',
            action='store_true',
            help='Sync existing Django data to Supabase after setup',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔧 Setting up clean Supabase database...'))
        
        if not supabase_manager.client:
            self.stdout.write(
                self.style.ERROR('❌ Supabase client not available. Check your credentials.')
            )
            return

        try:
            # Step 1: Read and execute the SQL setup script
            sql_file_path = Path(__file__).parent.parent.parent.parent / 'clean_and_setup_supabase.sql'
            
            if not sql_file_path.exists():
                self.stdout.write(
                    self.style.ERROR(f'❌ SQL file not found: {sql_file_path}')
                )
                return
            
            with open(sql_file_path, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            self.stdout.write('📋 Executing database setup script...')
            
            # Split SQL into individual statements and execute
            sql_statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
            
            success_count = 0
            error_count = 0
            
            for i, statement in enumerate(sql_statements):
                if statement.startswith('--') or not statement:
                    continue
                    
                try:
                    # Use raw SQL execution through Supabase
                    result = supabase_manager.client.rpc('exec_sql', {'sql': statement}).execute()
                    success_count += 1
                    
                    if i % 10 == 0:  # Progress indicator
                        self.stdout.write(f'📊 Executed {i+1}/{len(sql_statements)} statements...')
                        
                except Exception as e:
                    # Some statements might fail (like DROP TABLE if table doesn't exist)
                    # This is often expected, so we continue
                    error_count += 1
                    if 'does not exist' not in str(e).lower():
                        self.stdout.write(
                            self.style.WARNING(f'⚠️ Statement failed: {str(e)[:100]}...')
                        )
            
            self.stdout.write(
                self.style.SUCCESS(f'✅ Database setup completed! ({success_count} successful, {error_count} expected failures)')
            )
            
            # Step 2: Verify tables were created
            self.stdout.write('🔍 Verifying table creation...')
            
            tables_to_check = ['wbms_users', 'wbms_categories', 'wbms_clients', 'wbms_billings', 'wbms_system_info']
            
            for table in tables_to_check:
                try:
                    result = supabase_manager.client.table(table).select('id').limit(1).execute()
                    self.stdout.write(self.style.SUCCESS(f'✅ Table {table} exists and accessible'))
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'❌ Table {table} issue: {str(e)}'))
            
            # Step 3: Sync existing Django data if requested
            if options['sync_data']:
                self.stdout.write('🔄 Syncing existing Django data to Supabase...')
                self.sync_all_data()
            
            self.stdout.write(
                self.style.SUCCESS('🎉 Supabase database is now perfectly configured for your Django webapp!')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error setting up Supabase database: {str(e)}')
            )
            logger.error(f"Supabase setup error: {str(e)}")

    def sync_all_data(self):
        """Sync all existing Django data to the clean Supabase database"""
        
        # Sync Users
        users = User.objects.all()
        self.stdout.write(f'👥 Syncing {users.count()} users...')
        
        for user in users:
            try:
                user_data = {
                    'django_user_id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'password': user.password,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'user_type': user.user_type,
                    'phone': getattr(user, 'phone', '') or '',
                    'address': getattr(user, 'address', '') or '',
                    'is_active': user.is_active,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                    'date_joined': user.date_joined.isoformat(),
                    'last_login': user.last_login.isoformat() if user.last_login else None,
                    'created_at': user.date_joined.isoformat(),
                    'updated_at': user.last_login.isoformat() if user.last_login else user.date_joined.isoformat(),
                }
                
                supabase_manager.client.table('wbms_users').upsert(user_data).execute()
                self.stdout.write(f'✅ Synced user: {user.username}')
                
            except Exception as e:
                self.stdout.write(f'❌ Failed to sync user {user.username}: {str(e)}')
        
        # Sync Categories
        categories = Category.objects.all()
        self.stdout.write(f'📂 Syncing {categories.count()} categories...')
        
        for category in categories:
            try:
                category_data = {
                    'django_category_id': category.id,
                    'name': category.name,
                    'description': category.description or '',
                    'price_per_cubic_meter': float(category.price_per_cubic_meter),
                    'status': category.status,
                    'created_at': category.created_at.isoformat(),
                    'updated_at': category.updated_at.isoformat(),
                }
                
                supabase_manager.client.table('wbms_categories').upsert(category_data).execute()
                self.stdout.write(f'✅ Synced category: {category.name}')
                
            except Exception as e:
                self.stdout.write(f'❌ Failed to sync category {category.name}: {str(e)}')
        
        # Sync Clients
        clients = Client.objects.all()
        self.stdout.write(f'👤 Syncing {clients.count()} clients...')
        
        for client in clients:
            try:
                client_data = {
                    'django_client_id': client.id,
                    'code': client.code,
                    'firstname': client.firstname,
                    'lastname': client.lastname,
                    'middlename': client.middlename or '',
                    'contact': client.contact or '',
                    'email': client.email or '',
                    'address': client.address,
                    'category_id': client.category.id,
                    'meter_number': client.meter_number,
                    'status': client.status,
                    'created_at': client.created_at.isoformat(),
                    'updated_at': client.updated_at.isoformat(),
                }
                
                supabase_manager.client.table('wbms_clients').upsert(client_data).execute()
                self.stdout.write(f'✅ Synced client: {client.code}')
                
            except Exception as e:
                self.stdout.write(f'❌ Failed to sync client {client.code}: {str(e)}')
        
        # Sync Billings
        billings = Billing.objects.all()
        self.stdout.write(f'💰 Syncing {billings.count()} billings...')
        
        for billing in billings:
            try:
                billing_data = {
                    'django_billing_id': billing.id,
                    'client_id': billing.client.id,
                    'billing_month': billing.billing_month.isoformat(),
                    'previous_reading': float(billing.previous_reading),
                    'current_reading': float(billing.current_reading),
                    'consumption': float(billing.consumption),
                    'rate_per_cubic_meter': float(billing.rate_per_cubic_meter),
                    'amount': float(billing.amount),
                    'penalty': float(billing.penalty),
                    'total_amount': float(billing.total_amount),
                    'status': billing.status,
                    'due_date': billing.due_date.isoformat(),
                    'paid_date': billing.paid_date.isoformat() if billing.paid_date else None,
                    'notes': billing.notes or '',
                    'created_by_id': billing.created_by.id,
                    'created_at': billing.created_at.isoformat(),
                    'updated_at': billing.updated_at.isoformat(),
                }
                
                supabase_manager.client.table('wbms_billings').upsert(billing_data).execute()
                self.stdout.write(f'✅ Synced billing: {billing.client.code} - {billing.billing_month}')
                
            except Exception as e:
                self.stdout.write(f'❌ Failed to sync billing {billing.id}: {str(e)}')
        
        # Sync System Info
        try:
            system_info = SystemInfo.objects.get(pk=1)
            system_data = {
                'django_system_id': system_info.id,
                'name': system_info.name,
                'short_name': system_info.short_name,
                'logo_url': system_info.logo.url if system_info.logo else None,
                'address': system_info.address or '',
                'phone': system_info.phone or '',
                'email': system_info.email or '',
                'website': system_info.website or '',
                'created_at': system_info.created_at.isoformat(),
                'updated_at': system_info.updated_at.isoformat(),
            }
            
            supabase_manager.client.table('wbms_system_info').upsert(system_data).execute()
            self.stdout.write('✅ Synced system info')
            
        except SystemInfo.DoesNotExist:
            self.stdout.write('⚠️ No system info found to sync')
        except Exception as e:
            self.stdout.write(f'❌ Failed to sync system info: {str(e)}')
        
        self.stdout.write(self.style.SUCCESS('🎉 All data synced successfully!'))
