"""
Tenant middleware for multi-tenant request handling.
Extracts and validates tenant context from authenticated requests.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from loguru import logger

from app.core.exceptions import AuthorizationError, create_error_response


class TenantMiddleware(BaseHTTPMiddleware):
    """Middleware for tenant context extraction and validation."""
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request and extract tenant context.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware in chain
            
        Returns:
            HTTP response
        """
        # Skip for public endpoints (no user in state)
        if not hasattr(request.state, "user"):
            return await call_next(request)
        
        request_id = getattr(request.state, "request_id", None)
        
        try:
            user_info = request.state.user
            tenant_id = user_info.get("tenant_id")
            
            # Store tenant context
            request.state.tenant_id = tenant_id
            
            if tenant_id:
                logger.info(
                    "Tenant context established",
                    extra={
                        "tenant_id": tenant_id,
                        "user_id": user_info.get("sub"),
                    }
                )
            else:
                logger.warning(
                    "No tenant ID in token claims",
                    extra={
                        "user_id": user_info.get("sub"),
                    }
                )
            
            return await call_next(request)
            
        except Exception as e:
            logger.error(f"Tenant processing error: {str(e)}")
            return JSONResponse(
                status_code=500,
                content=create_error_response(
                    status_code=500,
                    message="Tenant processing failed",
                    detail=str(e),
                    request_id=request_id,
                )
            )
