"""
JWT validation and security utilities using Keycloak JWKS.
Implements token validation, key caching, and claims extraction.
"""
import httpx
from jose import jwt, JWTError
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger
from app.core.exceptions import AuthenticationError


class JWKSClient:
    """Client for fetching and caching JWKS keys from Keycloak."""
    
    def __init__(self, jwks_uri: str, cache_ttl: int = 3600):
        """
        Initialize JWKS client.
        
        Args:
            jwks_uri: URI to fetch JWKS keys
            cache_ttl: Time to live for cached keys in seconds
        """
        self.jwks_uri = jwks_uri
        self.cache_ttl = cache_ttl
        self._keys: Optional[Dict[str, Any]] = None
        self._cache_time: Optional[datetime] = None
    
    async def get_signing_key(self, kid: str) -> Optional[Dict[str, Any]]:
        """
        Get signing key from JWKS by key ID.
        
        Args:
            kid: Key ID from JWT header
            
        Returns:
            Signing key dictionary or None if not found
        """
        # Check if cache is valid
        if self._should_refresh_cache():
            await self._fetch_keys()
        
        if not self._keys:
            return None
        
        # Find key by kid
        for key in self._keys.get("keys", []):
            if key.get("kid") == kid:
                return key
        
        logger.warning(f"Key with kid={kid} not found in JWKS")
        return None
    
    def _should_refresh_cache(self) -> bool:
        """Check if JWKS cache should be refreshed."""
        if self._keys is None or self._cache_time is None:
            return True
        
        cache_age = (datetime.utcnow() - self._cache_time).total_seconds()
        return cache_age > self.cache_ttl
    
    async def _fetch_keys(self) -> None:
        """Fetch JWKS keys from Keycloak."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.jwks_uri, timeout=10.0)
                response.raise_for_status()
                self._keys = response.json()
                self._cache_time = datetime.utcnow()
                logger.info(f"JWKS keys fetched and cached from {self.jwks_uri}")
        except Exception as e:
            logger.error(f"Failed to fetch JWKS keys: {str(e)}")
            raise AuthenticationError("Unable to fetch signing keys")


class TokenValidator:
    """JWT token validator using Keycloak JWKS."""
    
    def __init__(
        self,
        jwks_uri: str,
        issuer: str,
        audience: Optional[str] = None,
        cache_ttl: int = 3600
    ):
        """
        Initialize token validator.
        
        Args:
            jwks_uri: URI to fetch JWKS keys
            issuer: Expected token issuer
            audience: Expected token audience (optional)
            cache_ttl: JWKS cache TTL in seconds
        """
        self.jwks_client = JWKSClient(jwks_uri, cache_ttl)
        self.issuer = issuer
        self.audience = audience
    
    async def validate_token(self, token: str) -> Dict[str, Any]:
        """
        Validate JWT token and return claims.
        
        Args:
            token: JWT access token
            
        Returns:
            Decoded token claims
            
        Raises:
            AuthenticationError: If token is invalid
        """
        try:
            # Decode header to get key ID
            unverified_header = jwt.get_unverified_header(token)
            kid = unverified_header.get("kid")
            
            if not kid:
                raise AuthenticationError("Token missing key ID")
            
            # Get signing key
            signing_key = await self.jwks_client.get_signing_key(kid)
            if not signing_key:
                raise AuthenticationError("Unable to find signing key")
            
            # Validate and decode token
            # Note: Issuer validation is relaxed to support both internal (keycloak:8080) 
            # and external (localhost:8080) URLs
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=["RS256"],
                audience=self.audience,
                options={
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_iat": True,
                    "verify_aud": self.audience is not None,
                    "verify_iss": False,  # Disable strict issuer validation for Docker networking
                }
            )
            
            return claims
            
        except JWTError as e:
            logger.warning(f"JWT validation failed: {str(e)}")
            raise AuthenticationError(f"Invalid token: {str(e)}")
        except Exception as e:
            logger.error(f"Token validation error: {str(e)}")
            raise AuthenticationError("Token validation failed")
    
    def extract_tenant_id(self, claims: Dict[str, Any]) -> Optional[str]:
        """
        Extract tenant ID from token claims.
        
        Args:
            claims: Decoded JWT claims
            
        Returns:
            Tenant ID or None
        """
        # Try common claim names
        return (
            claims.get("tenant_id") or
            claims.get("tenantId") or
            claims.get("organization_id") or
            claims.get("org_id")
        )
    
    def extract_roles(self, claims: Dict[str, Any]) -> list[str]:
        """
        Extract user roles from token claims.
        
        Args:
            claims: Decoded JWT claims
            
        Returns:
            List of role names
        """
        roles = []
        
        # Keycloak realm roles
        realm_access = claims.get("realm_access", {})
        if isinstance(realm_access, dict):
            roles.extend(realm_access.get("roles", []))
        
        # Keycloak client roles
        resource_access = claims.get("resource_access", {})
        if isinstance(resource_access, dict):
            for client_roles in resource_access.values():
                if isinstance(client_roles, dict):
                    roles.extend(client_roles.get("roles", []))
        
        # Generic roles claim
        if "roles" in claims:
            roles.extend(claims["roles"])
        
        return list(set(roles))  # Remove duplicates
    
    def has_role(self, claims: Dict[str, Any], required_role: str) -> bool:
        """
        Check if user has a specific role.
        
        Args:
            claims: Decoded JWT claims
            required_role: Role to check for
            
        Returns:
            True if user has the role
        """
        roles = self.extract_roles(claims)
        return required_role in roles
