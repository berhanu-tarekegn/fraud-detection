"""DeviceCheck provider adapter (mock)"""
from typing import Dict, Any
import logging

from app.services.providers.base import BaseProvider

logger = logging.getLogger(__name__)


class DeviceCheckProvider(BaseProvider):
    """Device reputation check provider (MVP mock)"""
    
    def make_cache_key(self, device_id: str = None, **kwargs) -> str:
        """Generate cache key"""
        return f"devicecheck:device:{device_id}"
    
    def normalize(self, raw_response: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize response to standard features"""
        # Extract relevant fields from mock response
        return {
            "device_reputation_score": raw_response.get("reputation_score", 72),
            "device_known_fraud": raw_response.get("known_fraud", False),
            "device_seen_days": raw_response.get("seen_days", 9)
        }
    
    async def call(self, device_id: str = None, **kwargs) -> Dict[str, Any]:
        """
        Call device check API (MVP: returns mock data).
        
        Args:
            device_id: Device identifier
            
        Returns:
            Mock device reputation data
        """
        logger.info(f"DeviceCheck call (mock)", extra={"device_id": device_id})
        
        # MVP: Return deterministic mock data
        # In production, this would make an actual HTTP call
        mock_response = {
            "device_id": device_id,
            "reputation_score": 72,
            "known_fraud": device_id and "fraud" in device_id.lower(),
            "seen_days": 9,
            "risk_level": "medium"
        }
        
        return mock_response

