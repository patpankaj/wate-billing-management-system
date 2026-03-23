from django import forms
from .models import WaterMeter

class WaterMeterForm(forms.ModelForm):
    class Meta:
        model = WaterMeter
        fields = ['device_id', 'device_name', 'meter_address', 'meter_type']
        widgets = {
            'device_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Device ID (e.g. WM-001)'}),
            'device_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Main Kitchen Meter'}),
            'meter_address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Block A, Flat 101'}),
            'meter_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Digital, Analog'}),
        }

from .models import PricingTier
class PricingTierForm(forms.ModelForm):
    class Meta:
        model = PricingTier
        fields = ['limit_liters', 'price_per_hundred_liters', 'tier_order']
        widgets = {
            'limit_liters': forms.NumberInput(attrs={'class': 'form-control'}),
            'price_per_hundred_liters': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tier_order': forms.NumberInput(attrs={'class': 'form-control'}),
        }
