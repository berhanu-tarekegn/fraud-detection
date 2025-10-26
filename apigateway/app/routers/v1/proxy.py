"""
Dynamic proxy router for forwarding requests to registered services.
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import JSONResponse
from loguru import logger
from typing import Any, Dict

from app.core.service_registry import service_registry
from app.adapters.service_client import ServiceClient
from app.core.exceptions import AuthorizationError

router = APIRouter(prefix="/api", tags=["Proxy"])


def get_current_user(request: Request) -> Dict[str, Any]:
    """
    Dependency to get current authenticated user.
    
    Args:
        request: FastAPI request object
        
    Returns:
        User information from token
    """
    if not hasattr(request.state, "user"):
        raise HTTPException(status_code=401, detail="Not authenticated")
    return request.state.user


@router.api_route(
    "/{service_name}/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"],
    summary="Proxy requests to registered services",
    description="Forward authenticated requests to downstream services based on service registry"
)
async def proxy_to_service(
    service_name: str,
    path: str,
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Proxy requests to registered services.
    
    URL Pattern: /api/{service_name}/{path}
    Example: /api/orchestrator/decisions -> routes to orchestrator service
    
    Args:
        service_name: Name of the registered service
        path: Path to forward to the service
        request: FastAPI request object
        user: Authenticated user info
        
    Returns:
        Response from downstream service
    """
    # Get service from registry
    service = service_registry.get_service(service_name)
    if not service:
        logger.warning(
            f"Service not found in registry",
            extra={
                "service_name": service_name,
                "user_id": user.get("sub"),
            }
        )
        raise HTTPException(
            status_code=404,
            detail=f"Service '{service_name}' not found in registry"
        )
    
    # Check service access based on user roles
    user_roles = user.get("roles", [])
    if not service_registry.check_service_access(service_name, user_roles):
        logger.warning(
            f"User lacks required roles for service",
            extra={
                "service_name": service_name,
                "user_id": user.get("sub"),
                "user_roles": user_roles,
                "required_roles": service.required_roles,
            }
        )
        raise HTTPException(
            status_code=403,
            detail=f"Insufficient permissions to access '{service_name}' service"
        )
    
    # Prepare request
    request_id = getattr(request.state, "request_id", None)
    tenant_id = getattr(request.state, "tenant_id", None)
    
    # Prepend /api to path for orchestrator service (backend uses /api prefix)
    if service_name == "orchestrator" and not path.startswith("/api"):
        path = f"/api/{path}" if not path.startswith("/") else f"/api{path}"
    
    # Forward headers (excluding host and connection headers)
    forward_headers = {}
    excluded_headers = {"host", "connection", "content-length", "transfer-encoding"}
    for key, value in request.headers.items():
        if key.lower() not in excluded_headers:
            forward_headers[key] = value
    
    # Add context headers
    if request_id:
        forward_headers["X-Request-ID"] = request_id
    if tenant_id:
        forward_headers["X-Tenant-ID"] = tenant_id
    if user.get("sub"):
        forward_headers["X-User-ID"] = user.get("sub")
    
    # Get request body if present
    body = None
    content_type = request.headers.get("content-type", "")
    
    if request.method in ["POST", "PUT", "PATCH"]:
        if "application/json" in content_type:
            try:
                body = await request.json()
            except:
                pass
        elif "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
            try:
                body = await request.form()
            except:
                pass
    
    # Get query parameters
    query_params = dict(request.query_params)
    
    logger.info(
        f"Proxying request to {service_name}",
        extra={
            "service": service_name,
            "path": path,
            "method": request.method,
            "user_id": user.get("sub"),
            "tenant_id": tenant_id,
            "request_id": request_id,
        }
    )
    
    # Create service client and forward request
    try:
        client = ServiceClient(service)
        response_data = await client.forward_request(
            method=request.method,
            path=path,
            headers=forward_headers,
            json=body if isinstance(body, dict) else None,
            params=query_params if query_params else None,
            data=body if not isinstance(body, dict) and body else None,
        )
        
        logger.info(
            f"Request to {service_name} completed successfully",
            extra={
                "service": service_name,
                "path": path,
                "method": request.method,
                "request_id": request_id,
            }
        )
        
        return JSONResponse(content=response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error proxying to {service_name}",
            extra={
                "service": service_name,
                "path": path,
                "error": str(e),
                "request_id": request_id,
            }
        )
        raise HTTPException(
            status_code=502,
            detail=f"Error communicating with {service_name}: {str(e)}"
        )
