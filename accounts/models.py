from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    USER_TYPE_CHOICES = [
        ('admin', 'Admin'),
        ('staff', 'Staff'),
        ('user', 'User'),
    ]
    
    user_type = models.CharField(
        max_length=10,
        choices=USER_TYPE_CHOICES,
        default='user'  # Changed default to 'user'
    )
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    
    # Wallet Information
    wallet_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    wallet_currency = models.CharField(max_length=10, default='INR')
    water_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text="Available water in liters")
    
    # Pricing Plan Information
    PRICING_PLAN_CHOICES = [
        ('ordinary', 'Ordinary'),
        ('tiered', 'Tiered'),
    ]
    pricing_plan_type = models.CharField(
        max_length=20,
        choices=PRICING_PLAN_CHOICES,
        default='ordinary'
    )
    ordinary_rate = models.DecimalField(max_digits=10, decimal_places=2, default=10.00)
    tiered_rates = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name="wbms_user_set",
        related_query_name="user",
        db_table="wbms_users_groups"
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name="wbms_user_set",
        related_query_name="user",
        db_table="wbms_users_user_permissions"
    )

    class Meta:
        db_table = 'wbms_users'

    def get_full_name(self):
        """Return the first_name plus the last_name, with a space in between."""
        full_name = f'{self.first_name} {self.last_name}'
        return full_name.strip() or self.username

    @property
    def name(self):
        return self.get_full_name()

    @property
    def pricing_plan_ordinary_rate(self):
        return self.ordinary_rate
    
    @pricing_plan_ordinary_rate.setter
    def pricing_plan_ordinary_rate(self, value):
        self.ordinary_rate = value

class SystemInfo(models.Model):
    name = models.CharField(max_length=200, default='Water Billing Management System')
    short_name = models.CharField(max_length=100, default='WBMS')
    logo = models.ImageField(upload_to='system/', blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'wbms_system_info'
        verbose_name = 'System Information'
        verbose_name_plural = 'System Information'

    def __str__(self):
        return self.name
