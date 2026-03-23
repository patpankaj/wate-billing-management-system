try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except ImportError:
    # Allow running without Celery for basic server functions
    celery_app = None
    __all__ = ()