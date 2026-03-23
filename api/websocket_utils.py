# api/websocket_utils.py
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import json
from django.utils import timezone

channel_layer = get_channel_layer()

def send_usage_update(user_id, data):
    """Send usage update via WebSocket"""
    try:
        async_to_sync(channel_layer.group_send)(
            f'usage_{user_id}',
            {
                'type': 'usage_message',
                'message': data,
                'timestamp': timezone.now().isoformat()
            }
        )
        return True
    except Exception as e:
        print(f"Error sending usage update: {e}")
        return False

def send_payment_update(user_id, data):
    """Send payment update via WebSocket"""
    try:
        async_to_sync(channel_layer.group_send)(
            f'payment_{user_id}',
            {
                'type': 'payment_message',
                'message': data,
                'timestamp': timezone.now().isoformat()
            }
        )
        return True
    except Exception as e:
        print(f"Error sending payment update: {e}")
        return False

def send_meter_status_update(meter_id, data):
    """Send meter status update via WebSocket"""
    try:
        async_to_sync(channel_layer.group_send)(
            f'meter_status_{meter_id}',
            {
                'type': 'meter_status_message',
                'message': data,
                'timestamp': timezone.now().isoformat()
            }
        )
        return True
    except Exception as e:
        print(f"Error sending meter status update: {e}")
        return False