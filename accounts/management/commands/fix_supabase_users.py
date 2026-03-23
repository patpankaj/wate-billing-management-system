from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.utils import supabase_manager
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Fix django_user_id NULL issue in Supabase users table'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be fixed without making changes',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔧 Fixing Supabase users table...'))
        
        if not supabase_manager.client:
            self.stdout.write(
                self.style.ERROR('❌ Supabase client not available. Check your credentials.')
            )
            return

        try:
            # Get all users from Django
            User = get_user_model()
            django_users = User.objects.all()
            
            self.stdout.write(f'📊 Found {len(django_users)} users in Django database')
            
            # Get all users from Supabase
            result = supabase_manager.client.table('wbms_users').select('*').execute()
            supabase_users = result.data
            
            self.stdout.write(f'📊 Found {len(supabase_users)} users in Supabase')
            
            # Create a mapping of username to Django user ID
            username_to_id = {user.username: user.id for user in django_users}
            
            # Find users with NULL django_user_id
            null_users = [user for user in supabase_users if user.get('django_user_id') is None]
            
            if not null_users:
                self.stdout.write(self.style.SUCCESS('✅ All users already have valid django_user_id values'))
                return
            
            self.stdout.write(f'🔍 Found {len(null_users)} users with NULL django_user_id')
            
            success_count = 0
            error_count = 0
            
            for supabase_user in null_users:
                username = supabase_user.get('username')
                
                if username in username_to_id:
                    django_id = username_to_id[username]
                    
                    if options['dry_run']:
                        self.stdout.write(f'🔍 Would fix user: {username} (Django ID: {django_id})')
                        success_count += 1
                    else:
                        try:
                            # Update the user in Supabase
                            update_result = supabase_manager.client.table('wbms_users').update({
                                'django_user_id': django_id
                            }).eq('username', username).execute()
                            
                            if update_result.data:
                                self.stdout.write(
                                    self.style.SUCCESS(f'✅ Fixed user: {username} (Django ID: {django_id})')
                                )
                                success_count += 1
                            else:
                                self.stdout.write(
                                    self.style.WARNING(f'⚠️ No update for user: {username}')
                                )
                                error_count += 1
                                
                        except Exception as e:
                            self.stdout.write(
                                self.style.ERROR(f'❌ Error updating user {username}: {str(e)}')
                            )
                            error_count += 1
                else:
                    # User not found in Django, assign a high ID to avoid conflicts
                    high_id = 1000 + supabase_user.get('id', 0)
                    
                    if options['dry_run']:
                        self.stdout.write(f'🔍 Would assign ID {high_id} to orphaned user: {username}')
                        success_count += 1
                    else:
                        try:
                            update_result = supabase_manager.client.table('wbms_users').update({
                                'django_user_id': high_id
                            }).eq('username', username).execute()
                            
                            if update_result.data:
                                self.stdout.write(
                                    self.style.WARNING(f'⚠️ Assigned ID {high_id} to orphaned user: {username}')
                                )
                                success_count += 1
                            else:
                                error_count += 1
                                
                        except Exception as e:
                            self.stdout.write(
                                self.style.ERROR(f'❌ Error assigning ID to user {username}: {str(e)}')
                            )
                            error_count += 1
            
            if options['dry_run']:
                self.stdout.write(
                    self.style.SUCCESS(f'🔍 Dry run complete: Would fix {success_count} users')
                )
                self.stdout.write('Run without --dry-run to apply changes')
            else:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Successfully fixed {success_count} users')
                )
                if error_count > 0:
                    self.stdout.write(
                        self.style.WARNING(f'⚠️ Failed to fix {error_count} users')
                    )
                
                # Final verification
                verify_result = supabase_manager.client.table('wbms_users').select('id', 'username').is_('django_user_id', 'null').execute()
                remaining_null = verify_result.data
                
                if remaining_null:
                    self.stdout.write(
                        self.style.WARNING(f'⚠️ {len(remaining_null)} users still have NULL django_user_id')
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS('✅ All users now have valid django_user_id values')
                    )
                    self.stdout.write(
                        self.style.SUCCESS('🎉 You can now run sync_users_to_supabase without errors!')
                    )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error fixing Supabase users: {str(e)}')
            )
