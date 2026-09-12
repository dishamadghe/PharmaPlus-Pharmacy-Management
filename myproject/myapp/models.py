from django.db import models
from django.utils import timezone
from datetime import date, timedelta

class Medicine(models.Model):
    CATEGORY_CHOICES = (
        ('Tablet', 'Tablet'),
        ('Capsule', 'Capsule'),
        ('Syrup', 'Syrup'),
        ('Injection', 'Injection'),
        ('Ointment', 'Ointment'),
        ('Drops', 'Drops'),
        ('Other', 'Other'),
    )

    name = models.CharField(max_length=150)
    generic_name = models.CharField(max_length=150, blank=True, null=True, help_text="Salt/Formula (e.g. Paracetamol 650mg)")
    brand = models.CharField(max_length=100, blank=True, null=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='Tablet')
    batch_no = models.CharField(max_length=50, unique=True)
    rack_location = models.CharField(max_length=50, blank=True, null=True)
    
    quantity = models.PositiveIntegerField(default=0)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    expiry_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_expired(self):
        return self.expiry_date < date.today()

    @property
    def is_near_expiry(self):
        today = date.today()
        # Agle 60 dino me expire hone wali
        return today <= self.expiry_date <= (today + timedelta(days=60))

    @property
    def is_low_stock(self):
        return self.quantity <= 10

    def __str__(self):
        return f"{self.name} ({self.batch_no})"


class DamagedStock(models.Model):
    REASON_CHOICES = (
        ('Expired', 'Expired Stock'),
        ('Damaged', 'Damaged / Broken Packaging'),
        ('Customer Return', 'Customer Return'),
    )
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=30, choices=REASON_CHOICES, default='Expired')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.medicine.name} - {self.quantity} qty ({self.reason})"


class Bill(models.Model):
    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=15, blank=True, null=True)
    doctor_name = models.CharField(max_length=120, blank=True, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Invoice #{self.id} - {self.customer_name}"


class BillItem(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='items')
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.medicine.name} x {self.quantity}"