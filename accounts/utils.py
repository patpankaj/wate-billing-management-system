import os
import logging
from supabase import create_client, Client
from django.conf import settings

logger = logging.getLogger(__name__)

class SupabaseManager:
    def __init__(self):
        self.supabase_url = getattr(settings, 'SUPABASE_URL', os.getenv('SUPABASE_URL'))
        self.supabase_key = getattr(settings, 'SUPABASE_ANON_KEY', os.getenv('SUPABASE_ANON_KEY'))
        self.client = None
        
        if self.supabase_url and self.supabase_key:
            try:
                self.client = create_client(self.supabase_url, self.supabase_key)
                logger.info("Supabase client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Supabase client: {str(e)}")
        else:
            logger.warning("Supabase credentials not found in settings")

    def sync_user_to_supabase(self, user):
        """Sync Django user to Supabase"""
        if not self.client:
            logger.warning("Supabase client not available")
            return False
        
        try:
            user_data = {
                'django_user_id': user.id,  # Fixed: Use django_user_id instead of id
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'user_type': user.user_type,
                'phone': getattr(user, 'phone', '') or '',
                'is_active': user.is_active,
                'date_joined': user.date_joined.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None,
                'created_at': user.created_at.isoformat() if hasattr(user, 'created_at') else user.date_joined.isoformat(),
                'updated_at': user.last_login.isoformat() if user.last_login else user.date_joined.isoformat(),
            }
            
            # Try to insert or update user in Supabase
            result = self.client.table('wbms_users').upsert(user_data).execute()
            
            if result.data:
                logger.info(f"User {user.username} synced to Supabase successfully")
                return True
            else:
                logger.error(f"Failed to sync user {user.username} to Supabase")
                return False
                
        except Exception as e:
            logger.error(f"Error syncing user {user.username} to Supabase: {str(e)}")
            return False

    def get_user_from_supabase(self, user_id):
        """Get user data from Supabase"""
        if not self.client:
            return None
        
        try:
            result = self.client.table('wbms_users').select('*').eq('id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting user from Supabase: {str(e)}")
            return None

# Global instance
supabase_manager = SupabaseManager()

def sync_user_to_supabase(user):
    """Sync a single Django user to Supabase - Function wrapper for management command"""
    try:
        result = supabase_manager.sync_user_to_supabase(user)
        return {
            'success': result,
            'error': None if result else 'Failed to sync user to Supabase'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def sync_all_users_to_supabase():
    """Sync all Django users to Supabase - Function for management command"""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    users = User.objects.all()

    success_count = 0
    failed_count = 0
    errors = []

    for user in users:
        try:
            result = supabase_manager.sync_user_to_supabase(user)
            if result:
                success_count += 1
                logger.info(f"Successfully synced user: {user.username}")
            else:
                failed_count += 1
                error_msg = f"Failed to sync user: {user.username}"
                errors.append(error_msg)
                logger.error(error_msg)

        except Exception as e:
            failed_count += 1
            error_msg = f"Error syncing user {user.username}: {str(e)}"
            errors.append(error_msg)
            logger.error(error_msg)

    return {
        'success': success_count,
        'failed': failed_count,
        'errors': errors,
        'total': users.count()
    }

def sync_client_to_supabase(client):
    """Sync a Django client to Supabase"""
    if not supabase_manager.client:
        logger.warning("Supabase client not available")
        return False

    try:
        client_data = {
            'id': client.id,
            'code': client.code,
            'firstname': client.firstname,
            'lastname': client.lastname,
            'contact': client.contact or '',
            'email': client.email or '',
            'address': client.address or '',
            'category_id': client.category.id if client.category else None,
            'category_name': client.category.name if client.category else '',
            'meter_number': client.meter_number or '',
            'status': client.status,
            'created_at': client.created_at.isoformat(),
            'updated_at': client.updated_at.isoformat(),
        }

        # Try to insert or update client in Supabase
        result = supabase_manager.client.table('wbms_clients').upsert(client_data).execute()

        if result.data:
            logger.info(f"Client {client.code} synced to Supabase successfully")
            return True
        else:
            logger.error(f"Failed to sync client {client.code} to Supabase")
            return False

    except Exception as e:
        logger.error(f"Error syncing client {client.code} to Supabase: {str(e)}")
        return False

def sync_category_to_supabase(category):
    """Sync a Django category to Supabase"""
    if not supabase_manager.client:
        logger.warning("Supabase client not available")
        return False

    try:
        category_data = {
            'id': category.id,
            'name': category.name,
            'price_per_cubic_meter': float(category.price_per_cubic_meter),
            'description': category.description or '',
            'created_at': category.created_at.isoformat(),
            'updated_at': category.updated_at.isoformat(),
        }

        # Try to insert or update category in Supabase
        result = supabase_manager.client.table('wbms_categories').upsert(category_data).execute()

        if result.data:
            logger.info(f"Category {category.name} synced to Supabase successfully")
            return True
        else:
            logger.error(f"Failed to sync category {category.name} to Supabase")
            return False

    except Exception as e:
        logger.error(f"Error syncing category {category.name} to Supabase: {str(e)}")
        return False

def sync_billing_to_supabase(billing):
    """Sync a Django billing record to Supabase"""
    if not supabase_manager.client:
        logger.warning("Supabase client not available")
        return False

    try:
        billing_data = {
            'id': billing.id,
            'client_id': billing.client.id,
            'client_code': billing.client.code,
            'client_name': billing.client.get_full_name(),
            'billing_month': billing.billing_month.isoformat(),
            'previous_reading': float(billing.previous_reading),
            'current_reading': float(billing.current_reading),
            'consumption': float(billing.consumption),
            'rate_per_cubic_meter': float(billing.rate_per_cubic_meter),
            'amount': float(billing.amount),
            'penalty': float(billing.penalty),
            'total_amount': float(billing.total_amount),
            'status': billing.status,
            'created_at': billing.created_at.isoformat(),
            'updated_at': billing.updated_at.isoformat(),
        }

        # Try to insert or update billing in Supabase
        result = supabase_manager.client.table('wbms_billings').upsert(billing_data).execute()

        if result.data:
            logger.info(f"Billing {billing.id} synced to Supabase successfully")
            return True
        else:
            logger.error(f"Failed to sync billing {billing.id} to Supabase")
            return False

    except Exception as e:
        logger.error(f"Error syncing billing {billing.id} to Supabase: {str(e)}")
        return False
