from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def send_alert(user, subject, message):
    """Send email and log phone alert (SMS simulation)"""
    # Email alert
    if user.email:
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=not settings.DEBUG,  # Fail silently in production
            )
            logger.info(f"Email alert sent to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send email alert to {user.email}: {str(e)}")
            # Don't re-raise - allow the application to continue

    # Phone alert (Simulating SMS)
    if hasattr(user, 'phone') and user.phone:
        logger.info(f"SMS ALERT to {user.phone}: {message}")
        # In a real scenario, you'd call an SMS API here (e.g., Twilio)
        print(f"📱 SMS Alert sent to {user.phone}: {subject}")
