from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.supabase_utils import supabase_manager

User = get_user_model()

class Command(BaseCommand):
    help = 'Fix duplicate username issues in Supabase'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Checking for duplicate usernames in Supabase..."))
        
        if not supabase_manager.is_available():
            self.stdout.write(self.style.ERROR("Supabase is not available!"))
            return
        
        try:
            # Get all users from Supabase
            result = supabase_manager.supabase.table('wbms_users').select('*').execute()
            
            if not result.data:
                self.stdout.write(self.style.SUCCESS("No users found in Supabase."))
                return
            
            # Find duplicates by username
            usernames = {}
            duplicates = []
            
            for user in result.data:
                username = user.get('username')
                if username in usernames:
                    duplicates.append(username)
                else:
                    usernames[username] = user
            
            if duplicates:
                self.stdout.write(self.style.WARNING(f"Found {len(set(duplicates))} duplicate usernames: {', '.join(set(duplicates))}"))
                
                # Fix duplicates
                for dup_username in set(duplicates):
                    self.fix_duplicate(dup_username)
            else:
                self.stdout.write(self.style.SUCCESS("No duplicate usernames found."))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {str(e)}"))
    
    def fix_duplicate(self, username):
        """Fix a duplicate username issue"""
        self.stdout.write(f"Fixing duplicate: {username}")
        
        try:
            # Get all users with this username from Supabase
            result = supabase_manager.supabase.table('wbms_users').select('*').eq('username', username).execute()
            
            if len(result.data) <= 1:
                return  # Not actually a duplicate
            
            # Get the Django user
            try:
                django_user = User.objects.get(username=username)
            except User.DoesNotExist:
                self.stdout.write(f"  ⚠️  Django user not found: {username}")
                return
            
            # Keep the first record, delete others
            records_to_keep = result.data[0]
            records_to_delete = result.data[1:]
            
            for record in records_to_delete:
                # Delete duplicate records
                supabase_manager.supabase.table('wbms_users').delete().eq('id', record['id']).execute()
                self.stdout.write(f"  🗑️  Deleted duplicate record ID: {record.get('id')}")
            
            # Update the kept record with Django data
            supabase_manager.sync_user_to_supabase(django_user)
            self.stdout.write(f"  ✅ Fixed duplicate for: {username}")
            
        except Exception as e:
            self.stdout.write(f"  ❌ Error fixing {username}: {str(e)}")