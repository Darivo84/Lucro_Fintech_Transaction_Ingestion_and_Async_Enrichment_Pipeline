from django.urls import path
from .views import TransactionIngestionView, AccountSummaryView

urlpatterns = [
    path('integrations/transactions/', TransactionIngestionView.as_view(), name='transaction-ingestion'),
    path('reports/account/<str:account_id>/summary/', AccountSummaryView.as_view(), name='account-summary'),
]
