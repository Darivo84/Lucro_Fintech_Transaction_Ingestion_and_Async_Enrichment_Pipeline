from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Account, Transaction
from unittest.mock import patch

class TransactionIngestionTests(APITestCase):
    def setUp(self):
        self.ingestion_url = reverse('transaction-ingestion')
        self.valid_payload = {
            "accounts": [
                {
                    "account_id": "acc_123",
                    "name": "Test Account",
                    "type": "depository",
                    "subtype": "checking",
                    "mask": "1111"
                }
            ],
            "transactions": [
                {
                    "transaction_id": "tx_001",
                    "account_id": "acc_123",
                    "amount": -100.50,
                    "iso_currency_code": "USD",
                    "date": "2025-10-30T08:00:00Z",
                    "authorized_date": "2025-10-30",
                    "name": "Test Transaction",
                    "merchant_name": "Test Merchant",
                    "payment_channel": "online",
                    "pending": False
                }
            ],
            "total_transactions": 1,
            "request_id": "req_001"
        }

    def test_successful_ingestion(self):
        """Test successful transaction batch ingestion"""
        response = self.client.post(
            self.ingestion_url,
            self.valid_payload,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertIn('batch_id', response.data)
        self.assertEqual(response.data['total_transactions'], 1)
        
        # Verify account was created
        self.assertTrue(Account.objects.filter(account_id='acc_123').exists())
        
        # Verify transaction was created with pending status
        transaction = Transaction.objects.get(transaction_id='tx_001')
        self.assertEqual(transaction.ingestion_status, 'pending')

    def test_ingestion_validation_error(self):
        """Test ingestion with invalid payload"""
        invalid_payload = self.valid_payload.copy()
        invalid_payload['total_transactions'] = 5  # Doesn't match actual count
        
        response = self.client.post(
            self.ingestion_url,
            invalid_payload,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('transactions.tasks.process_transaction_batch.delay')
    def test_async_processing_triggered(self, mock_task):
        """Test that Celery task is triggered after ingestion"""
        response = self.client.post(
            self.ingestion_url,
            self.valid_payload,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertTrue(mock_task.called)

class AccountSummaryTests(APITestCase):
    def setUp(self):
        self.account = Account.objects.create(
            account_id="acc_test",
            name="Test Account",
            type="depository",
            subtype="checking",
            mask="1234"
        )

    def test_account_summary_success(self):
        """Test successful account summary retrieval"""
        url = reverse('account-summary', kwargs={'account_id': 'acc_test'})
        response = self.client.get(
            url, 
            {'start_date': '2025-10-01', 'end_date': '2025-10-31'}
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['account_id'], 'acc_test')
        self.assertIn('metrics', response.data)
        self.assertIn('top_categories', response.data)

    def test_account_summary_missing_params(self):
        """Test account summary with missing date parameters"""
        url = reverse('account-summary', kwargs={'account_id': 'acc_test'})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_account_not_found(self):
        """Test account summary for non-existent account"""
        url = reverse('account-summary', kwargs={'account_id': 'nonexistent'})
        response = self.client.get(
            url,
            {'start_date': '2025-10-01', 'end_date': '2025-10-31'}
        )
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        