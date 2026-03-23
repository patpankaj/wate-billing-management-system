# api/settings.py (create this new file)
"""
API-specific configuration
"""

# Wallet limits
WALLET_MIN_RECHARGE = 10
WALLET_MAX_RECHARGE = 10000

# Water purchase limits
WATER_MIN_PURCHASE = 10

# Meter limits
MAX_USER_METERS = 5

# Pagination limits
PAGINATION_MAX_LIMIT = 100
PAGINATION_DEFAULT_LIMIT = 20