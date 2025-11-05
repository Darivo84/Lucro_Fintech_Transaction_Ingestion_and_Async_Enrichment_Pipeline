from rest_framework import serializers
from .models import Account, Transaction

class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ['account_id', 'name', 'type', 'subtype', 'mask']

class TransactionSerializer(serializers.ModelSerializer):
    account_id = serializers.CharField(write_only=True)

    class Meta:
        model = Transaction
        fields = [
            'transaction_id', 'account_id', 'amount', 'currency', 
            'date', 'authorized_date', 'merchant_name', 'description',
            'payment_channel', 'pending'
        ]

class BatchIngestionSerializer(serializers.Serializer):
    accounts = AccountSerializer(many=True)
    transactions = TransactionSerializer(many=True)
    total_transactions = serializers.IntegerField(min_value=0)
    request_id = serializers.CharField(max_length=100)

    def validate(self, data):
        if data['total_transactions'] != len(data['transactions']):
            raise serializers.ValidationError({
                'total_transactions': 'Must match actual transaction count'
            })
        return data

class BatchIngestionResponseSerializer(serializers.Serializer):
    batch_id = serializers.UUIDField()
    total_transactions = serializers.IntegerField()

class AccountSummarySerializer(serializers.Serializer):
    account_id = serializers.CharField()
    date_range = serializers.DictField()
    metrics = serializers.DictField()
    top_categories = serializers.ListField()
    processing_status = serializers.DictField()
    