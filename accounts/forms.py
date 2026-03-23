from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from .models import SystemInfo
from .supabase_utils import supabase_manager
import re
import logging

User = get_user_model()
logger = logging.getLogger(__name__)

class UserRegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your first name'
        })
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your last name'
        })
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email address'
        })
    )
    phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+91 9876543210',
            'pattern': r'[0-9+\-\s()]*',
            'title': 'Please enter a valid phone number'
        })
    )
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Choose a username'
        })
    )
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter password'
        })
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm password'
        })
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError("A user with this username already exists.")
        return username

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            # Remove all non-digit characters except +
            cleaned_phone = re.sub(r'[^\d+]', '', phone)

            # If phone starts with +91, validate as Indian number
            if cleaned_phone.startswith('+91'):
                if len(cleaned_phone) == 13 and cleaned_phone[3] in '6789':
                    return cleaned_phone  # Valid +91xxxxxxxxxx format
                else:
                    raise ValidationError("Please enter a valid Indian mobile number (+91 followed by 10 digits starting with 6, 7, 8, or 9).")

            # If phone starts with 91, validate as Indian number without +
            elif cleaned_phone.startswith('91') and len(cleaned_phone) == 12:
                if cleaned_phone[2] in '6789':
                    return '+' + cleaned_phone  # Convert to +91xxxxxxxxxx format
                else:
                    raise ValidationError("Please enter a valid Indian mobile number (91 followed by 10 digits starting with 6, 7, 8, or 9).")

            # If phone is 10 digits, validate as Indian mobile
            elif len(cleaned_phone) == 10:
                if cleaned_phone[0] in '6789':
                    return '+91' + cleaned_phone  # Convert to +91xxxxxxxxxx format
                else:
                    raise ValidationError("Indian mobile numbers must start with 6, 7, 8, or 9.")

            # General validation for other international formats (not Indian)
            elif len(cleaned_phone) >= 11 and len(cleaned_phone) <= 15 and not cleaned_phone.startswith('91'):
                return cleaned_phone  # Accept other international formats

            else:
                raise ValidationError("Please enter a valid phone number (10-15 digits). For Indian numbers, start with 6, 7, 8, or 9.")

        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.phone = self.cleaned_data.get('phone', '')
        user.user_type = 'user'  # Default user type for new registrations
        user.is_active = True
        
        if commit:
            user.save()

            # Sync to Supabase
            try:
                if supabase_manager.is_available():
                    supabase_manager.sync_user_to_supabase(user)
                    logger.info(f"New user {user.username} synced to Supabase")
                else:
                    logger.info(f"New user {user.username} created (Supabase not available)")
            except Exception as e:
                logger.error(f"Failed to sync new user to Supabase: {str(e)}")
                # Don't fail the registration if Supabase sync fails
                pass

            # User created successfully
            logger.info(f"New user {user.username} created successfully")
        return user


class SystemInfoForm(forms.ModelForm):
    """Form for system information settings"""

    class Meta:
        model = SystemInfo
        fields = ['name', 'short_name', 'address', 'phone', 'email', 'website']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter system name'
            }),
            'short_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter short name'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter system address'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+91 9876543210'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address'
            }),
            'website': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://example.com'
            }),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            # Remove all non-digit characters except +
            cleaned_phone = re.sub(r'[^\d+]', '', phone)
            if len(cleaned_phone) < 10 or len(cleaned_phone) > 15:
                raise ValidationError("Please enter a valid phone number (10-15 digits).")
        return phone
