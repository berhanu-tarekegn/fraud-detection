"""SIM KYC provider adapter (mock)"""
from typing import Dict, Any
import logging

from app.services.providers.base import BaseProvider

logger = logging.getLogger(__name__)


class SimKYCProvider(BaseProvider):
    """SIM KYC verification provider (MVP mock)"""
    
    def make_cache_key(self, sim_id: str = None, **kwargs) -> str:
        """Generate cache key"""
        return f"simkyc:sim:{sim_id}"
    
    def normalize(self, raw_response: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize response to standard features"""
        return {
            "sim_kyc_match": raw_response.get("kyc_verified", False),
            "sim_registered_name": raw_response.get("registered_name"),
            "sim_activation_date": raw_response.get("activation_date")
        }
    
    async def call(self, sim_id: str = None, **kwargs) -> Dict[str, Any]:
        """
        Call SIM KYC API (MVP: returns mock data).
        
        Args:
            sim_id: SIM card identifier
            
        Returns:
            Mock KYC verification data
        """
        logger.info(f"SimKYC call (mock)", extra={"sim_id": sim_id})
        
        # MVP: Return deterministic mock data
        mock_response = {
            "sim_id": sim_id,
            "kyc_verified": True,
            "registered_name": "Test User",
            "activation_date": "2024-01-15"
        }
        
        return mock_response

