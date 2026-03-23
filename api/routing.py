# api/routing.py
from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/usage-updates/(?P<user_id>\d+)/$', consumers.UsageConsumer.as_asgi()),
    re_path(r'ws/payment-updates/(?P<user_id>\d+)/$', consumers.PaymentConsumer.as_asgi()),
    re_path(r'ws/meter-status/(?P<meter_id>\d+)/$', consumers.MeterStatusConsumer.as_asgi()),
]