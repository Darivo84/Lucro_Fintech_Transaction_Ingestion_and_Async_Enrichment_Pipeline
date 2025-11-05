from django.contrib import admin
from .models import Account, Transaction

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ['account_id', 'name', 'type', 'created_at']
    search_fields = ['account_id', 'name']
    list_filter = ['type', 'created_at']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = [
        'transaction_id', 'account', 'amount', 'currency', 
        'date', 'category', 'ingestion_status'
    ]
    list_filter = ['ingestion_status', 'category', 'date']
    search_fields = ['transaction_id', 'description', 'merchant_name']
    readonly_fields = ['created_at', 'updated_at']
    