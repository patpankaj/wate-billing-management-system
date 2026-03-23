from django.core.management.base import BaseCommand
from django.db import connection
import os

class Command(BaseCommand):
    help = 'Create Supabase tables for Water Billing Management System'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔧 Creating Supabase tables...'))
        
        # Get the SQL file path
        sql_file_path = os.path.join('scripts', 'create_supabase_tables.sql')
        
        if not os.path.exists(sql_file_path):
            self.stdout.write(self.style.WARNING(f'⚠️  SQL file not found: {sql_file_path}'))
            self.stdout.write(self.style.WARNING('Creating tables manually...'))
            self.create_tables_manually()
            return
        
        try:
            # Read the SQL file
            with open(sql_file_path, 'r', encoding='utf-8') as file:
                sql_content = file.read()
            
            # Execute the SQL
            with connection.cursor() as cursor:
                # Split by semicolon and execute each statement
                sql_statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
                
                for i, statement in enumerate(sql_statements, 1):
                    try:
                        self.stdout.write(f'📝 Executing statement {i}/{len(sql_statements)}...')
                        cursor.execute(statement)
                        self.stdout.write(self.style.SUCCESS(f'✅ Statement {i} executed successfully'))
                    except Exception as e:
                        self.stdout.write(self.style.WARNING(f'⚠️  Statement {i} failed (might already exist): {str(e)}'))
            
            self.stdout.write(self.style.SUCCESS('🎉 Supabase tables setup completed!'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error setting up tables: {str(e)}'))
            self.stdout.write(self.style.WARNING('Trying manual table creation...'))
            self.create_tables_manually()

    def create_tables_manually(self):
        """Create tables manually if SQL file is not found"""
        try:
            with connection.cursor() as cursor:
                # Create users table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS wbms_users (
                        id SERIAL PRIMARY KEY,
                        django_user_id INTEGER UNIQUE NOT NULL,
                        username VARCHAR(150) UNIQUE NOT NULL,
                        email VARCHAR(254) NOT NULL,
                        first_name VARCHAR(150) DEFAULT '',
                        last_name VARCHAR(150) DEFAULT '',
                        phone VARCHAR(15) DEFAULT '',
                        address TEXT DEFAULT '',
                        user_type VARCHAR(10) DEFAULT 'user' CHECK (user_type IN ('admin', 'staff', 'user')),
                        is_active BOOLEAN DEFAULT true,
                        date_joined TIMESTAMP WITH TIME ZONE NOT NULL,
                        last_login TIMESTAMP WITH TIME ZONE,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)
                
                # Create system info table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS wbms_system_info (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(200) DEFAULT 'Water Billing Management System',
                        short_name VARCHAR(100) DEFAULT 'WBMS',
                        logo_url TEXT,
                        address TEXT,
                        phone VARCHAR(20),
                        email VARCHAR(254),
                        website TEXT,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)
                
                self.stdout.write(self.style.SUCCESS('✅ Tables created manually'))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Manual table creation failed: {str(e)}'))
