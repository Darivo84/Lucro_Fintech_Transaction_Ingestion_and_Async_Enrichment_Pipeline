import logging
import uuid
from django.db import transaction as db_transaction
from django.db.models import Sum, Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Account, Transaction
from .serializers import (
    BatchIngestionSerializer, 
    BatchIngestionResponseSerializer,
    AccountSummarySerializer
)
from .tasks import process_transaction_batch

logger = logging.getLogger(__name__)


class TransactionIngestionView(APIView):
    def post(self, request):
        serializer = BatchIngestionSerializer(data=request.data)
        
        if not serializer.is_valid():
            logger.warning(f"Invalid ingestion request: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        batch_id = uuid.uuid4()
        
        try:
            with db_transaction.atomic():
                # Create or update accounts
                account_map = {}
                for account_data in data['accounts']:
                    account, created = Account.objects.get_or_create(
                        account_id=account_data['account_id'],
                        defaults=account_data
                    )
                    account_map[account_data['account_id']] = account

                # Create transactions
                transaction_ids = []
                for tx_data in data['transactions']:
                    account_id = tx_data.pop('account_id')
                    account = account_map.get(account_id)
                    
                    if not account:
                        logger.error(f"Account {account_id} not found in batch")
                        continue

                    transaction, created = Transaction.objects.get_or_create(
                        transaction_id=tx_data['transaction_id'],
                        defaults={
                            **tx_data,
                            'account': account,
                            'description': tx_data.get('merchant_name', '') or tx_data.get('name', ''),
                        }
                    )
                    
                    if created:
                        transaction_ids.append(transaction.transaction_id)
                    else:
                        logger.info(f"Transaction {tx_data['transaction_id']} already exists")

        except Exception as e:
            logger.error(f"Batch ingestion failed for batch {batch_id}: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Failed to process batch'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # Trigger async processing
        if transaction_ids:
            process_transaction_batch.delay(str(batch_id), transaction_ids)
            logger.info(f"Started async processing for batch {batch_id} with {len(transaction_ids)} transactions")

        response_data = {
            'batch_id': batch_id,
            'total_transactions': len(transaction_ids)
        }
        
        response_serializer = BatchIngestionResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_202_ACCEPTED)


class AccountSummaryView(APIView):
    def get(self, request, account_id):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        # Validate required parameters
        if not start_date or not end_date:
            return Response(
                {'error': 'start_date and end_date parameters are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Convert to datetime objects for filtering
            from datetime import datetime
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            
            if start_dt > end_dt:
                return Response(
                    {'error': 'start_date must be before end_date'},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verify account exists
        try:
            account = Account.objects.get(account_id=account_id)
        except Account.DoesNotExist:
            return Response(
                {'error': 'Account not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )

        # Get transactions in date range
        transactions = Transaction.objects.filter(
            account=account,
            date__date__gte=start_date,
            date__date__lte=end_date
        )

        # Calculate metrics using Django aggregation (more efficient)
        metrics_aggregate = transactions.aggregate(
            total_spend=Sum('amount', filter=Q(amount__lt=0)),
            total_income=Sum('amount', filter=Q(amount__gt=0)),
        )
        
        total_transactions = transactions.count()
        total_spend = abs(metrics_aggregate['total_spend'] or 0)
        total_income = metrics_aggregate['total_income'] or 0
        net = total_income - total_spend

        # Get top categories by spend (using database aggregation)
        top_categories = (
            transactions
            .filter(amount__lt=0, category__isnull=False)
            .values('category')
            .annotate(
                total_spend=Sum('amount'),
                transaction_count=Count('id')
            )
            .order_by('total_spend')[:3]  # Most negative first (highest spend)
        )
        
        # Format top categories
        formatted_categories = [
            {
                'category': cat['category'],
                'total_spend': abs(float(cat['total_spend'])),
                'transaction_count': cat['transaction_count']
            }
            for cat in top_categories
        ]

        # Processing status breakdown (using aggregation)
        from django.db.models import Case, When, IntegerField
        status_counts = transactions.values('ingestion_status').annotate(count=Count('id'))
        status_breakdown = {
            status_code: 0 for status_code in ['pending', 'processing', 'completed', 'failed']
        }
        for item in status_counts:
            status_breakdown[item['ingestion_status']] = item['count']

        response_data = {
            'account_id': account_id,
            'date_range': {
                'start': start_date,
                'end': end_date
            },
            'metrics': {
                'total_transactions': total_transactions,
                'total_spend': float(total_spend),
                'total_income': float(total_income),
                'net': float(net)
            },
            'top_categories': formatted_categories,
            'processing_status': status_breakdown
        }

        serializer = AccountSummarySerializer(response_data)
        return Response(serializer.data)
