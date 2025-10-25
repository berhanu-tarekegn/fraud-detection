"""Base provider adapter"""
from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseProvider(ABC):
    """Base class for all provider adapters"""
    
    def __init__(self, provider_config: Dict[str, Any]):
        """
        Initialize provider.
        
        Args:
            provider_config: Provider configuration from database
        """
        self.config = provider_config
        self.name = provider_config.get("name")
        self.kind = provider_config.get("kind")
        self.base_url = provider_config.get("base_url")
        self.credentials = provider_config.get("credentials", {})
        self.timeout_ms = provider_config.get("timeout_ms", 1500)
    
    @abstractmethod
    def make_cache_key(self, **kwargs) -> str:
        """
        Generate cache key for this provider call.
        
        Args:
            **kwargs: Provider-specific parameters
            
        Returns:
            Cache key string
        """
        pass
    
    @abstractmethod
    def normalize(self, raw_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize provider response to standard format.
        
        Args:
            raw_response: Raw provider response
            
        Returns:
            Normalized features dict
        """
        pass
    
    @abstractmethod
    async def call(self, **kwargs) -> Dict[str, Any]:
        """
        Call the provider API.
        
        Args:
            **kwargs: Provider-specific parameters
            
        Returns:
            Raw provider response
        """
        pass

