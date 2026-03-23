from django.db import models
from categories.models import Category

class Client(models.Model):
    code = models.CharField(max_length=50, unique=True, help_text="Unique client code")
    firstname = models.CharField(max_length=100)
    lastname = models.CharField(max_length=100)
    middlename = models.CharField(max_length=100, blank=True, null=True)
    contact = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='clients')
    meter_number = models.CharField(max_length=100, unique=True)
    status = models.BooleanField(default=True, help_text="Active/Inactive")

    # Smart meter integration fields
    django_client_id = models.IntegerField(default=0, help_text="Start Meter Client ID")
    django_user_id = models.IntegerField(null=True, blank=True, help_text="User ID in the smart meter system")
    last_meter_reading = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    last_meter_reading_date = models.DateTimeField(null=True, blank=True)
    last_sync_date = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.code} - {self.get_full_name()}"

    def get_full_name(self):
        if self.middlename:
            return f"{self.firstname} {self.middlename} {self.lastname}"
        return f"{self.firstname} {self.lastname}"

    @property
    def full_name(self):
        return self.get_full_name()

    class Meta:
        db_table = 'wbms_clients'
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'
        ordering = ['lastname', 'firstname']

    def save(self, *args, **kwargs):
        if not self.django_client_id:
            # Generate a unique django_client_id if not present
            from django.db.models import Max
            max_id = Client.objects.aggregate(max_id=Max('django_client_id'))['max_id']
            self.django_client_id = (max_id or 0) + 1
        super().save(*args, **kwargs)
