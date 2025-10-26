"""
Authentication middleware for JWT token validation.
Validates Keycloak access tokens and attaches user info to request state.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from loguru import logger
from typing import Optional

from app.config import settings
from app.core.security import TokenValidator
from app.core.exceptions import AuthenticationError, create_error_response


# Public endpoints that don't require authentication
PUBLIC_PATHS = [
    "/v1/health",
    "/v1/register",
    "/v1/auth/login",
    "/v1/auth/token",
    "/docs",
    "/redoc",
    "/openapi.json",
]

# Paths that match exactly (not prefix match)
EXACT_PUBLIC_PATHS = ["/"]


class AuthMiddleware(BaseHTTPMiddleware):
    """Middleware for JWT token validation and user authentication."""
    
    def __init__(self, app, token_validator: TokenValidator):
        """
        Initialize auth middleware.
        
        Args:
            app: FastAPI application
            token_validator: Token validator instance
        """
        super().__init__(app)
        self.token_validator = token_validator
    
    def _is_public_path(self, path: str) -> bool:
        """Check if path is public and doesn't require authentication."""
        # Check exact matches first
        if path in EXACT_PUBLIC_PATHS:
            logger.info(f"AuthMiddleware: Path '{path}' is exact public path")
            return True
        
        # Check prefix matches
        for public_path in PUBLIC_PATHS:
            if path.startswith(public_path):
                logger.info(f"AuthMiddleware: Path '{path}' matched public path '{public_path}'")
                return True
        return False
    
    def _extract_token(self, request: Request) -> Optional[str]:
        """
        Extract bearer token from Authorization header.
        
        Args:
            request: HTTP request
            
        Returns:
            Access token or None
        """
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return None
        
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None
        
        return parts[1]
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request and validate authentication.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware in chain
            
        Returns:
            HTTP response
        """
        # DEBUG: Log all requests
        logger.info(f"AuthMiddleware: Processing {request.method} {request.url.path}")
        
        # Skip authentication for public paths
        if self._is_public_path(request.url.path):
            logger.info(f"AuthMiddleware: Public path, skipping auth for {request.url.path}")
            return await call_next(request)
        
        request_id = getattr(request.state, "request_id", None)
        
        try:
            # Extract token
            token = self._extract_token(request)
            logger.info(f"AuthMiddleware: Token extracted: {bool(token)}")
            
            if not token:
                raise AuthenticationError("Missing or invalid authorization header")
            
            # Validate token and get claims
            logger.info("AuthMiddleware: Validating token...")
            claims = await self.token_validator.validate_token(token)
            logger.info("AuthMiddleware: Token validated successfully")
            
            # Extract user information
            user_info = {
                "sub": claims.get("sub"),
                "email": claims.get("email"),
                "preferred_username": claims.get("preferred_username"),
                "name": claims.get("name"),
                "tenant_id": self.token_validator.extract_tenant_id(claims),
                "roles": self.token_validator.extract_roles(claims),
                "claims": claims,
            }
            
            # Attach to request state
            request.state.user = user_info
            request.state.token_claims = claims
            
            logger.info(
                "User authenticated",
                extra={
                    "user_id": user_info["sub"],
                    "tenant_id": user_info.get("tenant_id"),
                    "roles": user_info["roles"],
                }
            )
            
            return await call_next(request)
            
        except AuthenticationError as e:
            logger.warning(f"Authentication failed: {e.message}")
            return JSONResponse(
                status_code=e.status_code,
                content=create_error_response(
                    status_code=e.status_code,
                    message=e.message,
                    detail=e.detail,
                    request_id=request_id,
                )
            )
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            return JSONResponse(
                status_code=500,
                content=create_error_response(
                    status_code=500,
                    message="Authentication processing failed",
                    detail=str(e),
                    request_id=request_id,
                )
            )
