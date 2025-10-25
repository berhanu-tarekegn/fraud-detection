"""ID Blacklist provider adapter (mock)"""
from typing import Dict, Any
import logging

from app.services.providers.base import BaseProvider

logger = logging.getLogger(__name__)


class IDBlacklistProvider(BaseProvider):
    """ID blacklist check provider (MVP mock)"""
    
    def make_cache_key(self, national_id: str = None, **kwargs) -> str:
        """Generate cache key"""
        return f"idblacklist:nid:{national_id}"
    
    def normalize(self, raw_response: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize response to standard features"""
        return {
            "id_blacklisted": raw_response.get("is_blacklisted", False),
            "id_blacklist_reason": raw_response.get("reason"),
            "id_blacklist_since": raw_response.get("blacklisted_since")
        }
    
    async def call(self, national_id: str = None, **kwargs) -> Dict[str, Any]:
        """
        Call ID blacklist API (MVP: returns mock data).
        
        Args:
            national_id: National ID to check
            
        Returns:
            Mock blacklist status
        """
        logger.info(f"IDBlacklist call (mock)", extra={"national_id": national_id})
        
        # MVP: Return deterministic mock data
        # Blacklist IDs that contain "FRAUD" for testing
        is_blacklisted = national_id and "FRAUD" in national_id.upper()
        
        mock_response = {
            "national_id": national_id,
            "is_blacklisted": is_blacklisted,
            "reason": "Fraudulent activity detected" if is_blacklisted else None,
            "blacklisted_since": "2025-01-01" if is_blacklisted else None
        }
        
        return mock_response

