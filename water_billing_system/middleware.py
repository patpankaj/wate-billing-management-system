"""
Middleware to reload fresh user data on every request.
This ensures wallet_balance and other user fields are always current.
"""
from django.utils.deprecation import MiddlewareMixin


class RefreshUserMiddleware(MiddlewareMixin):
    """
    Middleware to reload user from database on every request.
    
    This fixes the issue where wallet_balance shows stale data from the session.
    The session caches the User object, but when wallet balance is updated,
    the session isn't automatically refreshed.
    
    This middleware ensures we always get fresh user data by reloading from DB.
    """
    
    def process_request(self, request):
        """
        Reload user from database before processing the request.
        """
        if request.user and request.user.is_authenticated and not request.user._state.adding:
            # Reload the user from database to get fresh data
            request.user.refresh_from_db()
        
        return None
