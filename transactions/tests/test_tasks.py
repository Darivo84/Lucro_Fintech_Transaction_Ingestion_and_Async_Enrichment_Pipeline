from django.test import TestCase
from unittest.mock import patch, MagicMock
from transactions.models import Account, Transaction
from transactions.tasks import process_transaction_batch
from datetime import datetime

class CeleryTaskTests(TestCase):
    def setUp(self):
        self.account = Account.objects.create(
            account_id="acc_test",
            name="Test Account",
            type="depository",
            subtype="checking",
            mask="1234"
        )
        
        self.transaction = Transaction.objects.create(
            transaction_id="tx_test_001",
            account=self.account,
            amount=-100.50,
            currency="USD",
            date=datetime.now(),
            merchant_name="Amazon",
            description="Amazon Marketplace",
            ingestion_status="pending"
        )

    @patch('transactions.tasks.TransactionCategorizer')
    def test_successful_transaction_processing(self, MockCategorizer):
        """Test successful transaction processing in Celery task"""
        # Mock the categorizer
        mock_categorizer = MockCategorizer.return_value
        mock_categorizer.process_transaction.return_value = {
            'category': 'Shopping',
            'status': 'completed'
        }

        # Execute task
        result = process_transaction_batch(
            "test_batch", 
            [self.transaction.transaction_id]
        )

        # Verify results
        self.assertEqual(result['processed'], 1)
        self.assertEqual(result['failed'], 0)
        
        # Refresh transaction from DB
        self.transaction.refresh_from_db()
        self.assertEqual(self.transaction.ingestion_status, 'completed')
        self.assertEqual(self.transaction.category, 'Shopping')

    def test_transaction_not_found(self):
        """Test task handling of non-existent transaction"""
        result = process_transaction_batch("test_batch", ["nonexistent_tx"])
        
        self.assertEqual(result['processed'], 0)
        self.assertEqual(result['failed'], 1)

    @patch('transactions.tasks.TransactionCategorizer.process_transaction')
    def test_processing_failure(self, mock_process):
        """Test task handling of processing failures"""
        mock_process.side_effect = Exception("Processing failed")
        
        result = process_transaction_batch(
            "test_batch", 
            [self.transaction.transaction_id]
        )
        
        self.assertEqual(result['processed'], 0)
        self.assertEqual(result['failed'], 1)
        
        # Transaction should be marked as failed
        self.transaction.refresh_from_db()
        self.assertEqual(self.transaction.ingestion_status, 'failed')
        