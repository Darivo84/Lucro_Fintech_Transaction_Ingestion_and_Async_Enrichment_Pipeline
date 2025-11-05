import requests
import json
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.conf import settings

class Command(BaseCommand):
    help = 'Simulate transaction batch ingestion'

    def handle(self, *args, **options):
        # Generate realistic test data
        test_data = self.generate_test_batch()
        
        self.stdout.write('Sending batch ingestion request...')
        self.stdout.write(f'Total transactions to ingest: {test_data["total_transactions"]}')
        
        try:
            response = requests.post(
                'http://web:8000/api/integrations/transactions/',
                json=test_data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 202:
                result = response.json()
                self.stdout.write(
                    self.style.SUCCESS(
                        f'\n✅ Successfully ingested batch!\n'
                        f'📦 Batch ID: {result["batch_id"]}\n'
                        f'📊 Total transactions: {result["total_transactions"]}'
                    )
                )
                
                # Show processing progress
                self.stdout.write('\n🎯 Processing Status:')
                self.stdout.write('   ✓ Transactions submitted for async processing')
                self.stdout.write('   ⏳ Celery worker processing with 0.5-1s delay per transaction')
                self.stdout.write(f'   ⏱️  Estimated completion: ~{result["total_transactions"] * 0.75:.0f}s')
                self.stdout.write('\n💡 Next Steps:')
                self.stdout.write('   • Check Django admin at http://localhost:8000/admin/')
                self.stdout.write('   • Monitor Celery worker logs for processing status')
                self.stdout.write('   • Query BI endpoint: /api/reports/account/acc_test_001/summary/')
                
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f'\n❌ Failed to ingest batch\n'
                        f'Status Code: {response.status_code}\n'
                        f'Response: {response.text}'
                    )
                )
                
        except requests.exceptions.ConnectionError:
            self.stdout.write(
                self.style.ERROR(
                    '\n❌ Connection Error\n'
                    'Could not connect to Django server.\n'
                    'Make sure Docker services are running: docker-compose up'
                )
            )
        except requests.exceptions.Timeout:
            self.stdout.write(
                self.style.ERROR('\n❌ Request timed out. Check if services are running.')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'\n❌ Unexpected error: {str(e)}')
            )

    def generate_test_batch(self):
        """Generate realistic test transaction data"""
        base_date = datetime.now() - timedelta(days=30)
        
        # Transaction data: (amount, name, merchant_name, payment_channel)
        # Negative amounts = expenses, Positive amounts = income
        transaction_templates = [
            # Expenses (negative amounts)
            (-120.50, "Amazon Marketplace", "Amazon", "online"),
            (-45.30, "Uber Ride", "Uber", "online"),
            (-299.00, "AWS Cloud Services", "AWS", "online"),
            (-15.75, "Starbucks Coffee", "Starbucks", "in_store"),
            (-89.99, "Netflix Subscription", "Netflix", "online"),
            (-35.20, "Shell Gas Station", "Shell", "in_store"),
            (-65.80, "Apple App Store", "Apple", "online"),
            (-22.50, "Pizza Hut", "Pizza Hut", "online"),
            (-150.00, "Microsoft Office", "Microsoft", "online"),
            (-9.99, "Spotify Premium", "Spotify", "online"),
            (-45.00, "Lyft Ride", "Lyft", "online"),
            (-299.99, "Google Cloud", "Google", "online"),
            (-75.60, "Whole Foods Market", "Whole Foods", "in_store"),
            
            # Income (positive amounts)
            (1500.00, "Stripe Payment", "Stripe", "online"),
            (2000.00, "Client Payment via PayPal", "PayPal", "online"),
        ]
        
        transactions = []
        for i, (amount, name, merchant, channel) in enumerate(transaction_templates):
            transaction_date = base_date + timedelta(days=i)
            transactions.append({
                "transaction_id": f"tx_sim_{datetime.now().strftime('%Y%m%d')}_{i:03d}",
                "account_id": "acc_test_001",
                "amount": amount,  # Keep the sign! Negative = expense, Positive = income
                "iso_currency_code": "USD",
                "date": transaction_date.isoformat() + "Z",
                "authorized_date": transaction_date.strftime('%Y-%m-%d'),
                "name": name,
                "merchant_name": merchant,
                "payment_channel": channel,
                "pending": False
                # Note: 'category' is intentionally omitted - will be populated by enrichment
            })
        
        return {
            "accounts": [
                {
                    "account_id": "acc_test_001",
                    "name": "Business Checking Account",
                    "type": "depository",
                    "subtype": "checking",
                    "mask": "0011"
                }
            ],
            "transactions": transactions,
            "total_transactions": len(transactions),
            "request_id": f"req_sim_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        }
