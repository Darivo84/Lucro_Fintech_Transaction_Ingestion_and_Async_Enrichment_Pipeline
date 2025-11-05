from django.db import models
from decimal import Decimal

class Account(models.Model):
    ACCOUNT_TYPES = [
        ('depository', 'Depository'),
        ('credit', 'Credit'),
        ('loan', 'Loan'),
        ('investment', 'Investment'),
    ]
    
    account_id = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=20, choices=ACCOUNT_TYPES)
    subtype = models.CharField(max_length=50)
    mask = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'accounts'

    def __str__(self):
        return f"{self.name} ({self.account_id})"


class Transaction(models.Model):
    INGESTION_STATUS = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    transaction_id = models.CharField(max_length=50, unique=True)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, to_field='account_id')
    amount = models.DecimalField(
        max_digits=15, 
        decimal_places=2
    )
    currency = models.CharField(max_length=3, default='USD')
    date = models.DateTimeField()
    authorized_date = models.DateField(null=True, blank=True)
    merchant_name = models.CharField(max_length=200, null=True, blank=True)
    description = models.TextField()
    category = models.CharField(max_length=100, null=True, blank=True)
    ingestion_status = models.CharField(
        max_length=20, 
        choices=INGESTION_STATUS, 
        default='pending'
    )
    payment_channel = models.CharField(max_length=50, null=True, blank=True)
    pending = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions'
        indexes = [
            models.Index(fields=['account', 'date']),
            models.Index(fields=['ingestion_status']),
            models.Index(fields=['category']),
        ]

    def __str__(self):
        return f"{self.transaction_id} - {self.amount} {self.currency}"
