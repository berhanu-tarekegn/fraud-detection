"""Provider registry"""
from typing import Dict, Type
import logging

from app.services.providers.base import BaseProvider
from app.services.providers.adapters.devicecheck import DeviceCheckProvider
from app.services.providers.adapters.idblacklist import IDBlacklistProvider
from app.services.providers.adapters.simkyc import SimKYCProvider
from app.services.providers.adapters.database import DatabaseProvider

logger = logging.getLogger(__name__)

# Registry of provider classes by kind
PROVIDER_REGISTRY: Dict[str, Type[BaseProvider]] = {
    "device_reputation": DeviceCheckProvider,
    "id_blacklist": IDBlacklistProvider,
    "sim_kyc": SimKYCProvider,
    "database": DatabaseProvider,
    "customer_identity": DatabaseProvider,
    "loan_portfolio": DatabaseProvider,
    "business_verification": DatabaseProvider,
    "payment_behavior": DatabaseProvider,
    "officer_behavior": DatabaseProvider,
}


def get_provider_adapter(provider_config: Dict) -> BaseProvider:
    """
    Get provider adapter instance for a provider config.
    
    Args:
        provider_config: Provider configuration dict
        
    Returns:
        Provider adapter instance
        
    Raises:
        ValueError: If provider kind is not registered
    """
    kind = provider_config.get("kind")
    
    if kind not in PROVIDER_REGISTRY:
        logger.warning(f"Unknown provider kind: {kind}, using base provider")
        # For unknown providers, we could return a generic HTTP provider
        raise ValueError(f"Unknown provider kind: {kind}")
    
    adapter_class = PROVIDER_REGISTRY[kind]
    return adapter_class(provider_config)

