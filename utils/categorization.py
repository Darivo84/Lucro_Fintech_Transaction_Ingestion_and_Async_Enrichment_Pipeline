import logging
from typing import Optional

logger = logging.getLogger(__name__)


class TransactionCategorizer:
    """
    Pluggable categorization system that can be swapped with LLM later.
    
    This class uses deterministic rule-based categorization.
    In production, this could be replaced with an LLM-based categorizer
    without changing the interface.
    """
    
    CATEGORY_RULES = {
        'shopping': {
            'keywords': ['amazon', 'walmart', 'target', 'ebay', 'etsy', 'retail', 'marketplace'],
            'merchants': ['amazon', 'walmart', 'target', 'ebay']
        },
        'transport': {
            'keywords': ['uber', 'lyft', 'taxi', 'train', 'bus', 'subway', 'gas', 'shell', 'bp'],
            'merchants': ['uber', 'lyft', 'shell']
        },
        'software': {
            'keywords': ['aws', 'azure', 'google cloud', 'digitalocean', 'github', 'slack', 'microsoft'],
            'merchants': ['aws', 'azure', 'google', 'github', 'microsoft']
        },
        'income': {
            'keywords': ['stripe', 'paypal', 'direct deposit', 'salary', 'payment received', 'client payment'],
            'merchants': ['stripe', 'paypal', 'venmo']
        },
        'food': {
            'keywords': ['restaurant', 'cafe', 'coffee', 'mcdonald', 'starbucks', 'pizza', 'whole foods'],
            'merchants': ['starbucks', 'mcdonald', 'pizza hut', 'whole foods']
        },
        'entertainment': {
            'keywords': ['netflix', 'spotify', 'cinema', 'theater', 'concert', 'apple', 'streaming'],
            'merchants': ['netflix', 'spotify', 'apple']
        }
    }

    def categorize_transaction(self, merchant_name: Optional[str], description: str) -> str:
        """
        Categorize transaction based on merchant name and description.
        
        Args:
            merchant_name: Optional merchant name from transaction
            description: Transaction description text
            
        Returns:
            Category name (title case) or 'Other' if no match found
        """
        if not description and not merchant_name:
            logger.warning("No merchant_name or description provided for categorization")
            return 'Other'
        
        # Build search text from available fields
        search_text = ''
        if merchant_name:
            search_text += merchant_name.lower() + ' '
        search_text += description.lower()

        # Check merchant names first (higher confidence)
        if merchant_name:
            merchant_lower = merchant_name.lower()
            for category, rules in self.CATEGORY_RULES.items():
                if any(merchant in merchant_lower for merchant in rules['merchants']):
                    logger.info(f"Categorized '{merchant_name}' as '{category.title()}' (merchant match)")
                    return category.title()

        # Check keywords in combined search text
        for category, rules in self.CATEGORY_RULES.items():
            if any(keyword in search_text for keyword in rules['keywords']):
                logger.info(f"Categorized as '{category.title()}' (keyword match)")
                return category.title()

        logger.info(f"No category match found, defaulting to 'Other'")
        return 'Other'

    def process_transaction(self, transaction_data: dict) -> dict:
        """
        Process a single transaction and return categorization result.
        
        This method provides a clean interface that can be easily replaced
        with an LLM-based implementation later. The calling code (Celery task)
        handles API latency simulation.
        
        Args:
            transaction_data: Dict containing 'merchant_name' and 'description'
            
        Returns:
            Dict with 'category' and 'status' keys
        """
        category = self.categorize_transaction(
            transaction_data.get('merchant_name'),
            transaction_data.get('description', '')
        )
        
        return {
            'category': category,
            'status': 'completed'
        }


class LLMTransactionCategorizer(TransactionCategorizer):
    """
    Example of how to extend with LLM in the future.
    This class would use OpenAI/Anthropic API instead of rules.
    """
    
    def categorize_transaction(self, merchant_name: Optional[str], description: str) -> str:
        """
        Override with LLM implementation.
        
        Example:
            prompt = f"Categorize this transaction: {merchant_name} - {description}"
            response = openai.ChatCompletion.create(...)
            return response.category
        """
        # For now, fall back to rule-based
        return super().categorize_transaction(merchant_name, description)
