"""
Supabase integration utilities for Water Billing Management System
with exponential backoff retry for handling statement timeouts.
Modern client initialisation (supabase >= 2.0).
"""
import logging
from django.conf import settings
from django.contrib.auth import get_user_model
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
from supabase import create_client, ClientOptions

# Import specific exceptions you might want to retry on
try:
    from httpx import ReadTimeout, ConnectTimeout
    HTTP_TIMEOUT_EXCEPTIONS = (ReadTimeout, ConnectTimeout)
except ImportError:
    HTTP_TIMEOUT_EXCEPTIONS = ()

logger = logging.getLogger(__name__)
User = get_user_model()


class SupabaseManager:
    """Manager class for Supabase operations – client is lazy‑loaded on first use."""

    def __init__(self):
        self.supabase_url = getattr(settings, 'SUPABASE_URL', None)
        self.supabase_key = getattr(settings, 'SUPABASE_SERVICE_ROLE_KEY', None)
        self._client = None
        self._client_initialized = False
        self._timeout = 120  # Increased from 60 to 120 seconds

    def _get_client(self):
        """Lazily initialise the Supabase client and return it."""
        if self._client_initialized:
            return self._client

        if not self.supabase_url or not self.supabase_key:
            logger.warning("Supabase credentials not found in settings")
            self._client_initialized = True
            self._client = None
            return None

        try:
            options = ClientOptions(
                postgrest_client_timeout=self._timeout,
                storage_client_timeout=self._timeout
            )
            self._client = create_client(
                self.supabase_url,
                self.supabase_key,
                options=options
            )
            logger.info(f"✅ Supabase client initialised with timeout {self._timeout}s")
            # Test connection
            self._client.table('wbms_users').select('count').limit(1).execute()
            logger.info("✅ Supabase connection test successful")
        except Exception as e:
            logger.error(f"❌ Failed to initialise Supabase client: {e}")
            self._client = None

        self._client_initialized = True
        return self._client

    def is_available(self):
        """Check if Supabase is available and configured."""
        return self._get_client() is not None

    # ------------------------------------------------------------------------
    # USER SYNC with RETRY logic (exponential backoff) – REDUCED RETRIES
    # ------------------------------------------------------------------------
    @retry(
        stop=stop_after_attempt(2),          # Reduced from 5 to 2
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    def sync_user_to_supabase(self, user):
        """
        Sync Django user to Supabase wbms_users table with automatic retries.
        """
        user_data = {
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'phone': getattr(user, 'phone', '') or '',
            'user_type': getattr(user, 'user_type', 'user'),
            'is_active': user.is_active,
            'date_joined': user.date_joined.isoformat() if user.date_joined else None,
            'last_login': user.last_login.isoformat() if user.last_login else None,
            'wallet_balance': float(getattr(user, 'wallet_balance', 0.0)),
            'wallet_currency': getattr(user, 'wallet_currency', 'INR'),
            'pricing_plan_type': getattr(user, 'pricing_plan_type', 'ordinary'),
            'ordinary_rate': float(getattr(user, 'ordinary_rate', 0.0)),
            'tiered_rates': getattr(user, 'tiered_rates', {}),
        }

        logger.info(f"📊 Syncing user: {user.username} ({user.email})")
        client = self._get_client()
        if not client:
            logger.warning("⚠️  Supabase not available, user data logged above")
            return False

        try:
            # Upsert on username (unique)
            client.table('wbms_users').upsert(user_data, on_conflict='username').execute()
            logger.info(f"✅ User {user.username} synced to Supabase")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to sync user {user.username}: {e}")
            # Fallback: try update by django_user_id if upsert fails
            try:
                user_data['django_user_id'] = user.id
                client.table('wbms_users').update(user_data).eq('django_user_id', user.id).execute()
                logger.info(f"✅ User {user.username} updated by django_user_id")
                return True
            except Exception as e2:
                logger.error(f"❌ Fallback update also failed: {e2}")
                raise

    def sync_all_users_to_supabase(self):
        """Sync all Django users to Supabase"""
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available for bulk user sync")
            return False

        try:
            users = User.objects.all()
            success_count = 0
            error_count = 0
            for user in users:
                if self.sync_user_to_supabase(user):
                    success_count += 1
                else:
                    error_count += 1
            logger.info(f"Bulk user sync completed: {success_count} success, {error_count} errors")
            return True
        except Exception as e:
            logger.error(f"Failed to bulk sync users to Supabase: {str(e)}")
            return False

    def delete_user_from_supabase(self, user_id):
        """Delete user from Supabase by Django user ID"""
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available for user deletion")
            return False

        try:
            user = User.objects.get(id=user_id)
            client.table('wbms_users').delete().eq('username', user.username).execute()
            logger.info(f"Deleted user {user.username} (ID: {user_id}) from Supabase")
            return True
        except User.DoesNotExist:
            logger.error(f"User with ID {user_id} not found in Django")
            return False
        except Exception as e:
            logger.error(f"Failed to delete user {user_id} from Supabase: {str(e)}")
            return False

    # ------------------------------------------------------------------------
    # CATEGORY SYNC FUNCTIONS (with retry)
    # ------------------------------------------------------------------------
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    def sync_category_to_supabase(self, category):
        """Sync Django category to Supabase wbms_categories table"""
        category_data = {
            'django_category_id': category.id,
            'name': category.name,
            'description': category.description or '',
            'price_per_cubic_meter': float(category.price_per_cubic_meter),
            'status': category.status,
        }

        logger.info(f"📊 Syncing category: {category.name}")
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available, category data logged above")
            return False

        try:
            client.table('wbms_categories').upsert(category_data, on_conflict='name').execute()
            logger.info(f"✅ Category {category.name} synced to Supabase")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to sync category {category.name}: {e}")
            raise

    def delete_category_from_supabase(self, category_id):
        """Delete category from Supabase by Django category ID"""
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available for category deletion")
            return False
        try:
            client.table('wbms_categories').delete().eq('django_category_id', category_id).execute()
            logger.info(f"Deleted category ID {category_id} from Supabase")
            return True
        except Exception as e:
            logger.error(f"Failed to delete category {category_id}: {e}")
            return False

    # ------------------------------------------------------------------------
    # CLIENT SYNC FUNCTIONS (with retry)
    # ------------------------------------------------------------------------
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    def sync_client_to_supabase(self, client):
        """Sync Django client to Supabase wbms_clients table"""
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
        }

        logger.info(f"📊 Syncing client: {client.code}")
        supabase = self._get_client()
        if not supabase:
            logger.warning("Supabase not available, client data logged above")
            return False

        try:
            supabase.table('wbms_clients').upsert(client_data, on_conflict='code').execute()
            logger.info(f"✅ Client {client.code} synced to Supabase")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to sync client {client.code}: {e}")
            raise

    def delete_client_from_supabase(self, client_id):
        """Delete client from Supabase by Django client ID"""
        supabase = self._get_client()
        if not supabase:
            logger.warning("Supabase not available for client deletion")
            return False
        try:
            supabase.table('wbms_clients').delete().eq('django_client_id', client_id).execute()
            logger.info(f"Deleted client ID {client_id} from Supabase")
            return True
        except Exception as e:
            logger.error(f"Failed to delete client {client_id}: {e}")
            return False

    # ------------------------------------------------------------------------
    # BILLING SYNC FUNCTIONS (with retry)
    # ------------------------------------------------------------------------
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    def sync_billing_to_supabase(self, billing):
        """Sync Django billing to Supabase wbms_billings table"""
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
        }

        logger.info(f"📊 Syncing billing for client {billing.client.code} - {billing.billing_month}")
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available, billing data logged above")
            return False

        try:
            client.table('wbms_billings').upsert(billing_data, on_conflict='django_billing_id').execute()
            logger.info(f"✅ Billing {billing.id} synced to Supabase")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to sync billing {billing.id}: {e}")
            raise

    def delete_billing_from_supabase(self, billing_id):
        """Delete billing from Supabase by Django billing ID"""
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available for billing deletion")
            return False
        try:
            client.table('wbms_billings').delete().eq('django_billing_id', billing_id).execute()
            logger.info(f"Deleted billing ID {billing_id} from Supabase")
            return True
        except Exception as e:
            logger.error(f"Failed to delete billing {billing_id}: {e}")
            return False

    # ------------------------------------------------------------------------
    # USAGE LOG SYNC FUNCTIONS
    # ------------------------------------------------------------------------
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    def sync_usagelog_to_supabase(self, usage_log):
        """
        Sync Django usage log (meter reading) to Supabase wbms_usagelogs table.
        """
        usage_data = {
            'django_usagelog_id': usage_log.id,
            'client_id': usage_log.client.id,
            'timestamp': usage_log.timestamp.isoformat(),
            'usage_liters': float(usage_log.usage_liters),
            'cost': float(usage_log.cost),
            'valve_status': usage_log.valve_status,
            'battery_status': usage_log.battery_status,
        }

        logger.info(f"📊 Syncing usage log for client {usage_log.client.id} at {usage_log.timestamp}")
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available, usage log data logged above")
            return False

        try:
            client.table('wbms_usagelogs').upsert(usage_data, on_conflict='django_usagelog_id').execute()
            logger.info(f"✅ Usage log {usage_log.id} synced to Supabase")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to sync usage log {usage_log.id}: {e}")
            raise

    def delete_usagelog_from_supabase(self, usage_log_id):
        """Delete usage log from Supabase by Django usage log ID"""
        client = self._get_client()
        if not client:
            logger.warning("Supabase not available for usage log deletion")
            return False
        try:
            client.table('wbms_usagelogs').delete().eq('django_usagelog_id', usage_log_id).execute()
            logger.info(f"Deleted usage log ID {usage_log_id} from Supabase")
            return True
        except Exception as e:
            logger.error(f"Failed to delete usage log {usage_log_id}: {e}")
            return False

    # ------------------------------------------------------------------------
    # CONNECTION TEST
    # ------------------------------------------------------------------------
    def test_connection(self):
        """Test Supabase connection"""
        client = self._get_client()
        if not client:
            return False, "Supabase client not initialized"
        try:
            client.table('wbms_users').select('count').limit(1).execute()
            return True, "Connection successful"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"


# Global instance (client is lazy)
supabase_manager = SupabaseManager()


# Signal handlers (to be connected in apps.py)
def sync_user_on_save(sender, instance, created, **kwargs):
    supabase_manager.sync_user_to_supabase(instance)


def sync_user_on_delete(sender, instance, **kwargs):
    supabase_manager.delete_user_from_supabase(instance.id)