"""
Admin endpoints for user management.
Requires admin role from JWT token.
"""
from fastapi import APIRouter, Request, Depends, HTTPException, status
from typing import Dict, Any

from app.schemas.user_registration import AnalystRegistrationRequest, UserRegistrationResponse
from app.services.analyst_registration_service import AnalystRegistrationService

router = APIRouter(prefix="/v1/admin", tags=["Admin"])


def get_current_user(request: Request) -> Dict[str, Any]:
    """
    Dependency to get current authenticated user.
    
    Args:
        request: FastAPI request object
        
    Returns:
        User information from token
    """
    return request.state.user


def require_admin_role(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Dependency to ensure user has admin role.
    
    Args:
        user: Current user from JWT token
        
    Returns:
        User if admin
        
    Raises:
        HTTPException: 403 if user is not admin
    """
    roles = user.get("roles", [])
    
    # Check for admin or super_admin role
    if "admin" not in roles and "super_admin" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    
    return user


@router.post("/register-analyst", response_model=UserRegistrationResponse)
async def register_analyst(
    request: AnalystRegistrationRequest,
    current_request: Request,
    admin_user: Dict[str, Any] = Depends(require_admin_role)
) -> UserRegistrationResponse:
    """
    Register a new analyst user (admin only).
    
    This endpoint allows administrators to create analyst accounts.
    The process:
    1. Creates user in Keycloak with specified role
    2. Syncs user to backend database for case assignment
    3. Returns registration status
    
    **Admin privileges required.**
    
    Args:
        request: Analyst registration details
        current_request: FastAPI request for context
        admin_user: Admin user from JWT token (injected)
        
    Returns:
        Registration response with user details
        
    Raises:
        403: If user is not admin
        409: If user already exists
        500: If registration fails
    """
    # Get request ID for logging correlation
    request_id = getattr(current_request.state, "request_id", None)
    
    # Get admin's tenant_id to assign to new user
    admin_tenant_id = admin_user.get("tenant_id")
    
    # Initialize service
    service = AnalystRegistrationService()
    
    # Register analyst
    result = await service.register_analyst(
        registration_request=request,
        tenant_id=admin_tenant_id,
        request_id=request_id,
    )
    
    # Return appropriate status code based on result
    if result.status == "error":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT if "already exists" in result.message else status.HTTP_400_BAD_REQUEST,
            detail=result.message
        )
    
    return result
