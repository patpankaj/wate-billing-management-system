import threading
import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .supabase_utils import supabase_manager

logger = logging.getLogger(__name__)
User = get_user_model()


def async_sync_user_to_supabase(user):
    """Run sync in a separate thread"""
    try:
        supabase_manager.sync_user_to_supabase(user)
    except Exception as e:
        logger.error(f"Background sync failed for user {user.id}: {e}")


@receiver(post_save, sender=User)
def sync_user_on_save(sender, instance, created, **kwargs):
    """Trigger user sync after save (non-blocking)"""
    thread = threading.Thread(target=async_sync_user_to_supabase, args=(instance,))
    thread.daemon = True
    thread.start()


@receiver(post_delete, sender=User)
def sync_user_on_delete(sender, instance, **kwargs):
    """Delete user from Supabase after Django delete (non-blocking)"""
    def delete_task():
        try:
            supabase_manager.delete_user_from_supabase(instance.id)
        except Exception as e:
            logger.error(f"Background delete failed for user {instance.id}: {e}")

    thread = threading.Thread(target=delete_task)
    thread.daemon = True
    thread.start()