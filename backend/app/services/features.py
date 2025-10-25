"""Feature composition service"""
import logging
import re
from typing import Dict, Any, Tuple
from sqlalchemy.orm import Session

from app.schemas.rule import RuleDSL
from app.services.enrichment import fetch_features

logger = logging.getLogger(__name__)


async def compose_features(
    db: Session,
    rule_dsl: RuleDSL,
    context: Dict[str, Any],
    caller_features: Dict[str, Any] = None
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """
    Compose features from caller-provided and external sources.
    
    Args:
        db: Database session
        rule_dsl: Rule DSL
        context: Context data
        caller_features: Features provided by caller (optional)
        
    Returns:
        Tuple of (combined_features, errors_by_provider)
    """
    # Start with caller-provided features
    combined_features = caller_features.copy() if caller_features else {}
    errors = {}
    
    # Fetch external features
    for ext_feature in rule_dsl.external.features:
        provider_name = ext_feature.provider
        cache_ttl = ext_feature.cache_ttl_sec
        
        # Resolve payload template
        resolved_payload = _resolve_payload_template(ext_feature.payload, context)
        
        # Fetch features
        try:
            features, error = await fetch_features(
                db,
                provider_name,
                resolved_payload,
                cache_ttl
            )
            
            if error:
                errors[provider_name] = error
                logger.warning(
                    f"External feature fetch failed",
                    extra={"provider": provider_name, "error": error}
                )
            else:
                # Namespace features by provider name
                combined_features[provider_name] = features
                logger.debug(
                    f"External features fetched",
                    extra={"provider": provider_name, "features": list(features.keys())}
                )
        
        except Exception as e:
            error_msg = str(e)
            errors[provider_name] = error_msg
            logger.error(
                f"Exception fetching external features",
                extra={"provider": provider_name, "error": error_msg}
            )
    
    logger.info(
        "Feature composition complete",
        extra={
            "total_features": len(combined_features),
            "external_providers": len(rule_dsl.external.features),
            "errors": len(errors)
        }
    )
    
    return combined_features, errors


def _resolve_payload_template(template: Dict[str, str], context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Resolve payload template by replacing {field} with context[field].
    
    Args:
        template: Payload template with {field} placeholders
        context: Context data
        
    Returns:
        Resolved payload
    """
    resolved = {}
    
    for key, value in template.items():
        if isinstance(value, str):
            # Replace {field} with context value
            matches = re.findall(r'\{(\w+)\}', value)
            if matches:
                # Simple replacement - just the field value
                field = matches[0]
                resolved[key] = context.get(field, value)
            else:
                resolved[key] = value
        else:
            resolved[key] = value
    
    return resolved

