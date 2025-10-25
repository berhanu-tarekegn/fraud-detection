"""
Service registry management endpoints (admin only).
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from loguru import logger
from typing import List, Dict, Any

from app.core.service_registry import service_registry, ServiceEndpoint
from app.core.exceptions import AuthorizationError

router = APIRouter(prefix="/v1/services", tags=["Service Management"])


def get_current_user(request: Request) -> Dict[str, Any]:
    """Get current authenticated user."""
    if not hasattr(request.state, "user"):
        raise HTTPException(status_code=401, detail="Not authenticated")
    return request.state.user


def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Require super_admin role."""
    roles = user.get("roles", [])
    if "super_admin" not in roles:
        logger.warning(
            "Unauthorized service management attempt",
            extra={"user_id": user.get("sub"), "roles": roles}
        )
        raise HTTPException(
            status_code=403,
            detail="super_admin role required for service management"
        )
    return user


@router.get(
    "",
    response_model=List[ServiceEndpoint],
    summary="List registered services",
    description="Get list of all registered services in the gateway"
)
async def list_services(
    user: Dict[str, Any] = Depends(get_current_user)
) -> List[ServiceEndpoint]:
    """
    List all registered services.
    
    Returns:
        List of service endpoints
    """
    logger.info(
        "Listing registered services",
        extra={"user_id": user.get("sub")}
    )
    return service_registry.list_services()


@router.get(
    "/{service_name}",
    response_model=ServiceEndpoint,
    summary="Get service details",
    description="Get configuration details for a specific service"
)
async def get_service(
    service_name: str,
    user: Dict[str, Any] = Depends(get_current_user)
) -> ServiceEndpoint:
    """
    Get service details by name.
    
    Args:
        service_name: Name of the service
        user: Authenticated user
        
    Returns:
        Service endpoint configuration
    """
    service = service_registry.get_service(service_name)
    if not service:
        raise HTTPException(
            status_code=404,
            detail=f"Service '{service_name}' not found"
        )
    return service


@router.post(
    "",
    response_model=ServiceEndpoint,
    summary="Register new service",
    description="Register a new service in the gateway (admin only)"
)
async def register_service(
    service: ServiceEndpoint,
    user: Dict[str, Any] = Depends(require_admin)
) -> ServiceEndpoint:
    """
    Register a new service (admin only).
    
    Args:
        service: Service endpoint configuration
        user: Authenticated admin user
        
    Returns:
        Registered service configuration
    """
    logger.info(
        "Registering new service",
        extra={
            "service_name": service.name,
            "base_url": service.base_url,
            "admin_user": user.get("sub"),
        }
    )
    
    service_registry.register_service(service)
    return service


@router.delete(
    "/{service_name}",
    summary="Unregister service",
    description="Remove a service from the gateway (admin only)"
)
async def unregister_service(
    service_name: str,
    user: Dict[str, Any] = Depends(require_admin)
) -> Dict[str, str]:
    """
    Unregister a service (admin only).
    
    Args:
        service_name: Name of the service to remove
        user: Authenticated admin user
        
    Returns:
        Success message
    """
    logger.info(
        "Unregistering service",
        extra={
            "service_name": service_name,
            "admin_user": user.get("sub"),
        }
    )
    
    if not service_registry.remove_service(service_name):
        raise HTTPException(
            status_code=404,
            detail=f"Service '{service_name}' not found"
        )
    
    return {"message": f"Service '{service_name}' unregistered successfully"}


@router.get(
    "/{service_name}/health",
    summary="Check service health",
    description="Check health status of a registered service"
)
async def check_service_health(
    service_name: str,
    user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Check service health.
    
    Args:
        service_name: Name of the service
        user: Authenticated user
        
    Returns:
        Service health status
    """
    service = service_registry.get_service(service_name)
    if not service:
        raise HTTPException(
            status_code=404,
            detail=f"Service '{service_name}' not found"
        )
    
    from app.adapters.service_client import ServiceClient
    client = ServiceClient(service)
    health_status = await client.health_check()
    
    return {
        "service": service_name,
        "health": health_status,
    }
