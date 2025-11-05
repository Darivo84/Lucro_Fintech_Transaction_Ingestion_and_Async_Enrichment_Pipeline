import logging
import time
import random
from celery import shared_task
from django.db import transaction as db_transaction
from django.utils import timezone
from .models import Transaction
from utils.categorization import TransactionCategorizer

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def process_transaction_batch(self, batch_id, transaction_ids):
    """
    Process a batch of transactions asynchronously.
    Enriches each transaction with category and simulates external API latency.
    """
    logger.info(f"Starting processing for batch {batch_id} with {len(transaction_ids)} transactions")
    
    categorizer = TransactionCategorizer()
    processed_count = 0
    failed_count = 0

    for transaction_id in transaction_ids:
        try:
            with db_transaction.atomic():
                transaction = Transaction.objects.select_for_update().get(
                    transaction_id=transaction_id,
                    ingestion_status='pending'
                )
                
                # Update status to processing
                transaction.ingestion_status = 'processing'
                transaction.save(update_fields=['ingestion_status', 'updated_at'])

                # Process transaction
                result = categorizer.process_transaction({
                    'merchant_name': transaction.merchant_name,
                    'description': transaction.description
                })

                # Simulate external API latency (0.5-1 second per transaction)
                latency = random.uniform(0.5, 1.0)
                time.sleep(latency)
                logger.debug(f"Simulated API latency: {latency:.2f}s for transaction {transaction_id}")

                # Update with category and completed status
                transaction.category = result['category']
                transaction.ingestion_status = 'completed'
                transaction.updated_at = timezone.now()
                transaction.save()

                processed_count += 1
                logger.info(f"Successfully processed transaction {transaction_id} - Category: {result['category']}")

        except Transaction.DoesNotExist:
            logger.warning(f"Transaction {transaction_id} not found or not in pending status")
            failed_count += 1
        except Exception as e:
            logger.error(f"Failed to process transaction {transaction_id}: {str(e)}", exc_info=True)
            
            # Mark as failed
            try:
                with db_transaction.atomic():
                    transaction = Transaction.objects.get(transaction_id=transaction_id)
                    transaction.ingestion_status = 'failed'
                    transaction.save(update_fields=['ingestion_status', 'updated_at'])
            except Transaction.DoesNotExist:
                pass
            
            failed_count += 1

    logger.info(f"Batch {batch_id} processing completed: {processed_count} successful, {failed_count} failed")
    return {
        'batch_id': batch_id,
        'processed': processed_count,
        'failed': failed_count,
        'total': len(transaction_ids)
    }
