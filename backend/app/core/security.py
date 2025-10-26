"""Security utilities - JWT Authentication with Role-Based Access Control"""
from fastapi import Header, HTTPException, status, Depends, Request
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any, List
from functools import wraps
from jose import jwt, JWTError
import httpx
from datetime import datetime
import logging

from app.core.config import settings
from app.db.session import get_db

logger = logging.getLogger(__name__)

# JWKS cache
_jwks_cache: Optional[Dict[str, Any]] = None
_jwks_cache_time: Optional[datetime] = None
JWKS_CACHE_TTL = settings.JWKS_CACHE_TTL  # seconds


async def get_jwks_keys() -> Dict[str, Any]:
    """Fetch JWKS keys from Keycloak with caching."""
    global _jwks_cache, _jwks_cache_time
    
    # Check cache validity
    if _jwks_cache and _jwks_cache_time:
        cache_age = (datetime.utcnow() - _jwks_cache_time).total_seconds()
        if cache_age < JWKS_CACHE_TTL:
            return _jwks_cache
    
    # Fetch new keys
    jwks_uri = settings.keycloak_jwks_uri
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(jwks_uri, timeout=10.0)
            response.raise_for_status()
            _jwks_cache = response.json()
            _jwks_cache_time = datetime.utcnow()
            logger.info("JWKS keys refreshed")
            return _jwks_cache
    except Exception as e:
        logger.error(f"Failed to fetch JWKS keys: {str(e)}")
        if _jwks_cache:  # Return stale cache if available
            return _jwks_cache
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to fetch signing keys"
        )


async def verify_jwt_token(
    authorization: str = Header(..., description="Bearer token")
) -> Dict[str, Any]:
    """
    Verify JWT token from Authorization header and return claims.
    
    Args:
        authorization: Authorization header with Bearer token
        
    Returns:
        Decoded JWT claims containing user info and roles
        
    Raises:
        HTTPException: 401 if token is invalid
    """
    # Extract token from Bearer header
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected 'Bearer <token>'"
        )
    
    token = authorization.split(" ")[1]
    
    try:
        # Get unverified header to extract kid
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        
        if not kid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token missing key ID"
            )
        
        # Get JWKS keys
        jwks = await get_jwks_keys()
        
        # Find matching key
        signing_key = None
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                signing_key = key
                break
        
        if not signing_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to find signing key"
            )
        
        # Decode and validate token
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_iat": True,
                "verify_iss": False,  # Relaxed for Docker networking
                "verify_aud": False,  # Keycloak uses "account" as audience
            }
        )
        
        return claims
        
    except JWTError as e:
        logger.warning(f"JWT validation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Token validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token validation failed"
        )


def extract_roles(claims: Dict[str, Any]) -> List[str]:
    """
    Extract roles from JWT claims, filtering out Keycloak system roles.
    
    Args:
        claims: Decoded JWT claims
        
    Returns:
        List of application role names (excludes Keycloak system roles)
    """
    # Keycloak system roles to filter out
    SYSTEM_ROLES = {
        "offline_access",
        "uma_authorization",
        "default-roles-fraud-realm",
        "view-profile",
        "manage-account",
        "manage-account-links",
    }
    
    roles = []
    
    # Keycloak realm roles
    realm_access = claims.get("realm_access", {})
    if isinstance(realm_access, dict):
        roles.extend(realm_access.get("roles", []))
    
    # Direct roles claim (from our custom mapper)
    if "roles" in claims and isinstance(claims["roles"], list):
        roles.extend(claims["roles"])
    
    # Keycloak client roles
    resource_access = claims.get("resource_access", {})
    if isinstance(resource_access, dict):
        for client_roles in resource_access.values():
            if isinstance(client_roles, dict):
                roles.extend(client_roles.get("roles", []))
    
    # Filter out system roles and return unique application roles
    app_roles = [role for role in set(roles) if role not in SYSTEM_ROLES]
    
    # Prioritize our application roles in order of authority
    ROLE_PRIORITY = ["super_admin", "admin", "manager", "senior_analyst", "analyst", "viewer"]
    
    for priority_role in ROLE_PRIORITY:
        if priority_role in app_roles:
            return [priority_role] + [r for r in app_roles if r != priority_role]
    
    return app_roles


async def get_current_user(
    authorization: str = Header(..., description="Bearer token"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get current user information from JWT token and backend database.
    
    Args:
        authorization: Authorization header with Bearer token
        db: Database session
        
    Returns:
        Dictionary with user information, user_id, role, and roles
    """
    from app.models.user import User
    
    claims = await verify_jwt_token(authorization)
    keycloak_id = claims.get("sub")
    
    # Query backend database to get user_id and role
    user = db.query(User).filter(User.keycloak_id == keycloak_id).first()
    
    user_data = {
        "keycloak_id": keycloak_id,
        "sub": keycloak_id,
        "email": claims.get("email"),
        "preferred_username": claims.get("preferred_username"),
        "name": claims.get("name"),
        "tenant_id": claims.get("tenant_id"),
        "roles": extract_roles(claims),
        "claims": claims,
    }
    
    # Add backend user information if found
    if user:
        user_data["user_id"] = user.user_id
        user_data["role"] = user.role
        user_data["full_name"] = user.full_name
        user_data["team"] = user.team
    else:
        # Log warning if user not synced to backend
        logger.warning(
            "User exists in Keycloak but not in backend database",
            extra={"keycloak_id": keycloak_id, "email": claims.get("email")}
        )
        user_data["user_id"] = None
        user_data["role"] = None
    
    return user_data


def require_role(*required_roles: str):
    """
    Decorator factory for role-based access control.
    
    Usage:
        @require_role("super_admin", "analyst")
        async def protected_endpoint(user: dict = Depends(get_current_user)):
            ...
    
    Args:
        required_roles: One or more role names required to access the endpoint
        
    Returns:
        Dependency function that checks roles
    """
    async def role_checker(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_roles = user.get("roles", [])
        
        # Check if user has any of the required roles
        if not any(role in user_roles for role in required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {', '.join(required_roles)}"
            )
        
        return user
    
    return role_checker


# Legacy API key support (deprecated but kept for backward compatibility)
async def verify_api_key(
    x_api_key: str = Header(...),
    db: Session = Depends(get_db)
) -> str:
    """
    DEPRECATED: Use JWT authentication instead.
    Legacy API key validation for backward compatibility.
    """
    logger.warning("API key authentication is deprecated. Please use JWT tokens.")
    
    # Check if it's the dev API key
    if x_api_key == settings.API_KEY:
        return x_api_key
    
    # Check database for user-specific API key
    from app.models.user import User
    user = db.query(User).filter(
        User.api_key == x_api_key,
        User.is_active == True
    ).first()
    
    if user:
        return x_api_key
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Invalid API key"
    )
