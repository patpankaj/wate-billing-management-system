from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.utils import sync_all_users_to_supabase, sync_user_to_supabase

User = get_user_model()

class Command(BaseCommand):
    help = 'Sync all Django users to Supabase database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-id',
            type=int,
            help='Sync specific user by ID',
        )
        parser.add_argument(
            '--username',
            type=str,
            help='Sync specific user by username',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be synced without actually syncing',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔄 Starting user synchronization to Supabase...'))
        
        if options['dry_run']:
            self.stdout.write(self.style.WARNING('🔍 DRY RUN MODE - No actual changes will be made'))
        
        if options['user_id']:
            # Sync specific user by ID
            try:
                user = User.objects.get(id=options['user_id'])
                self.sync_single_user(user, options['dry_run'])
                    
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'❌ User with ID {options["user_id"]} not found'))
                
        elif options['username']:
            # Sync specific user by username
            try:
                user = User.objects.get(username=options['username'])
                self.sync_single_user(user, options['dry_run'])
                    
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'❌ User with username "{options["username"]}" not found'))
        else:
            # Sync all users
            if options['dry_run']:
                users = User.objects.all()
                self.stdout.write(f'📊 Found {users.count()} users to sync:')
                for user in users:
                    self.stdout.write(f'   - {user.username} ({user.get_full_name()}) - {user.user_type}')
            else:
                results = sync_all_users_to_supabase()
                
                self.stdout.write(self.style.SUCCESS(f'✅ Successfully synced: {results["success"]} users'))
                
                if results['failed'] > 0:
                    self.stdout.write(self.style.WARNING(f'⚠️  Failed to sync: {results["failed"]} users'))
                    for error in results['errors']:
                        self.stdout.write(self.style.ERROR(f'   - {error}'))
                
                self.stdout.write(self.style.SUCCESS('🎉 User synchronization completed!'))

    def sync_single_user(self, user, dry_run=False):
        """Sync a single user"""
        if dry_run:
            self.stdout.write(f'🔍 Would sync user: {user.username} ({user.get_full_name()}) - {user.user_type}')
            return
            
        result = sync_user_to_supabase(user)
        
        if result['success']:
            self.stdout.write(self.style.SUCCESS(f'✅ Successfully synced user: {user.username}'))
        else:
            self.stdout.write(self.style.ERROR(f'❌ Failed to sync user {user.username}: {result["error"]}'))
