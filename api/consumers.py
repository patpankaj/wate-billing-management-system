# api/consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

class UsageConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        try:
            self.user_id = self.scope['url_route']['kwargs']['user_id']
            self.room_group_name = f'usage_{self.user_id}'
            
            # Join room group
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            logger.info(f"Usage WebSocket connected for user {self.user_id}")
        except Exception as e:
            logger.error(f"Error connecting Usage WebSocket: {e}")
            await self.close()

    async def disconnect(self, close_code):
        try:
            # Leave room group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            logger.info(f"Usage WebSocket disconnected for user {self.user_id}")
        except Exception as e:
            logger.error(f"Error disconnecting Usage WebSocket: {e}")

    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            message = text_data_json.get('message', '')
            
            # Send message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'usage_message',
                    'message': message
                }
            )
        except json.JSONDecodeError:
            logger.error("Invalid JSON received")
        except Exception as e:
            logger.error(f"Error in receive: {e}")

    async def usage_message(self, event):
        """Handle usage_message event from group"""
        try:
            message = event['message']
            
            # Send message to WebSocket
            await self.send(text_data=json.dumps({
                'type': 'usage_update',
                'message': message,
                'timestamp': event.get('timestamp', '')
            }))
        except Exception as e:
            logger.error(f"Error in usage_message: {e}")

class PaymentConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        try:
            self.user_id = self.scope['url_route']['kwargs']['user_id']
            self.room_group_name = f'payment_{self.user_id}'
            
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            logger.info(f"Payment WebSocket connected for user {self.user_id}")
        except Exception as e:
            logger.error(f"Error connecting Payment WebSocket: {e}")
            await self.close()

    async def disconnect(self, close_code):
        try:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            logger.info(f"Payment WebSocket disconnected for user {self.user_id}")
        except Exception as e:
            logger.error(f"Error disconnecting Payment WebSocket: {e}")

    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            message = text_data_json.get('message', '')
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'payment_message',
                    'message': message
                }
            )
        except json.JSONDecodeError:
            logger.error("Invalid JSON received")
        except Exception as e:
            logger.error(f"Error in receive: {e}")

    async def payment_message(self, event):
        """Handle payment_message event from group"""
        try:
            message = event['message']
            
            await self.send(text_data=json.dumps({
                'type': 'payment_update',
                'message': message,
                'timestamp': event.get('timestamp', '')
            }))
        except Exception as e:
            logger.error(f"Error in payment_message: {e}")

    async def payment_update(self, event):
        """Handle payment_update event (legacy support)"""
        await self.send(text_data=json.dumps(event))

class MeterStatusConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        try:
            self.meter_id = self.scope['url_route']['kwargs']['meter_id']
            self.room_group_name = f'meter_status_{self.meter_id}'
            
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            logger.info(f"MeterStatus WebSocket connected for meter {self.meter_id}")
        except Exception as e:
            logger.error(f"Error connecting MeterStatus WebSocket: {e}")
            await self.close()

    async def disconnect(self, close_code):
        try:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            logger.info(f"MeterStatus WebSocket disconnected for meter {self.meter_id}")
        except Exception as e:
            logger.error(f"Error disconnecting MeterStatus WebSocket: {e}")

    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            message = text_data_json.get('message', '')
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'meter_status_message',
                    'message': message
                }
            )
        except json.JSONDecodeError:
            logger.error("Invalid JSON received")
        except Exception as e:
            logger.error(f"Error in receive: {e}")

    async def meter_status_message(self, event):
        """Handle meter_status_message event from group"""
        try:
            message = event['message']
            
            await self.send(text_data=json.dumps({
                'type': 'status_update',
                'message': message,
                'timestamp': event.get('timestamp', '')
            }))
        except Exception as e:
            logger.error(f"Error in meter_status_message: {e}")

    async def meter_status_update(self, event):
        """Handle meter_status_update event (legacy support)"""
        await self.send(text_data=json.dumps(event))