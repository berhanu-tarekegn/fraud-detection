"""Provider enrichment service with caching and rate limiting"""
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.provider import Provider
from app.models.provider_call import ProviderCall
from app.models.cache import FeatureCache
from app.services.providers.registry import get_provider_adapter
from app.core.rate_limit import rate_limiter
from app.core.errors import ProviderError, RateLimitError

logger = logging.getLogger(__name__)


async def fetch_features(
    db: Session,
    provider_name: str,
    payload: Dict[str, Any],
    cache_ttl_sec: int = 900,
    correlation_id: Optional[str] = None
) -> Tuple[Dict[str, Any], Optional[str]]:
    """
    Fetch features from a provider with caching and rate limiting.
    
    Args:
        db: Database session
        provider_name: Provider name
        payload: Provider call payload
        cache_ttl_sec: Cache TTL in seconds
        correlation_id: Optional correlation ID for audit
        
    Returns:
        Tuple of (normalized_features, error_message)
    """
    # Load provider config
    provider = db.query(Provider).filter(Provider.name == provider_name).first()
    if not provider:
        logger.error(f"Provider not found: {provider_name}")
        return {}, f"Provider not found: {provider_name}"
    
    if not provider.enabled:
        logger.warning(f"Provider disabled: {provider_name}")
        return {}, f"Provider disabled: {provider_name}"
    
    # Get provider adapter
    try:
        adapter = get_provider_adapter({
            "name": provider.name,
            "kind": provider.kind,
            "base_url": provider.base_url,
            "credentials": provider.credentials,
            "timeout_ms": provider.timeout_ms
        })
    except Exception as e:
        logger.error(f"Failed to initialize provider adapter: {e}")
        return {}, str(e)
    
    # Generate cache key
    cache_key = adapter.make_cache_key(**payload)
    
    # Check cache
    cached = db.query(FeatureCache).filter(
        FeatureCache.cache_key == cache_key,
        FeatureCache.expires_at > datetime.utcnow()
    ).first()
    
    if cached:
        logger.info(f"Cache hit", extra={"cache_key": cache_key})
        
        # Log as cached call
        _log_provider_call(
            db,
            provider.provider_id,
            correlation_id,
            None,
            payload,
            None,
            None,
            0,
            True,
            None
        )
        
        return cached.features, None
    
    # Check rate limit
    rate_limit_key = f"provider:{provider.provider_id}"
    if not rate_limiter.check_rate_limit(rate_limit_key, provider.rate_limit_rps):
        logger.warning(f"Rate limit exceeded for provider {provider_name}")
        return {}, "Rate limit exceeded"
    
    # Make provider call
    start_time = time.time()
    error_msg = None
    response_status = None
    response_body = None
    normalized_features = {}
    
    try:
        raw_response = await adapter.call(**payload)
        response_status = 200
        response_body = raw_response
        
        # Normalize response
        normalized_features = adapter.normalize(raw_response)
        
        # Store in cache
        expires_at = datetime.utcnow() + timedelta(seconds=cache_ttl_sec)
        cache_entry = FeatureCache(
            cache_key=cache_key,
            features=normalized_features,
            expires_at=expires_at
        )
        db.merge(cache_entry)
        db.commit()
        
        logger.info(
            f"Provider call successful",
            extra={"provider": provider_name, "cache_key": cache_key}
        )
        
    except Exception as e:
        error_msg = str(e)
        logger.error(
            f"Provider call failed: {e}",
            extra={"provider": provider_name, "error": error_msg}
        )
    
    # Calculate duration
    duration_ms = int((time.time() - start_time) * 1000)
    
    # Log provider call
    _log_provider_call(
        db,
        provider.provider_id,
        correlation_id,
        None,  # endpoint
        payload,
        response_status,
        response_body,
        duration_ms,
        False,
        error_msg
    )
    
    return normalized_features, error_msg


def _log_provider_call(
    db: Session,
    provider_id: Any,
    correlation_id: Optional[str],
    endpoint: Optional[str],
    request_payload: Dict[str, Any],
    response_status: Optional[int],
    response_body: Optional[Dict[str, Any]],
    duration_ms: int,
    cached: bool,
    error: Optional[str]
):
    """Log a provider call to audit table"""
    try:
        call = ProviderCall(
            provider_id=provider_id,
            correlation_id=correlation_id,
            endpoint=endpoint,
            request_payload=request_payload,
            response_status=response_status,
            response_body=response_body,
            duration_ms=duration_ms,
            cached=cached,
            error=error
        )
        db.add(call)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to log provider call: {e}")
        db.rollback()

