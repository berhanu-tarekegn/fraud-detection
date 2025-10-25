"""
User information endpoint.
Returns decoded user information from JWT token.
"""
from fastapi import APIRouter, Request, Depends
from typing import Dict, Any

router = APIRouter(prefix="/v1", tags=["Users"])


def get_current_user(request: Request) -> Dict[str, Any]:
    """
    Dependency to get current authenticated user.
    
    Args:
        request: FastAPI request object
        
    Returns:
        User information from token
    """
    return request.state.user


@router.get("/me")
async def get_user_info(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Get current user information.
    
    Returns decoded user information from Keycloak token.
    
    Returns:
        User information including ID, email, roles, and tenant
    """
    return {
        "user_id": user.get("sub"),
        "email": user.get("email"),
        "username": user.get("preferred_username"),
        "name": user.get("name"),
        "tenant_id": user.get("tenant_id"),
        "roles": user.get("roles", []),
    }
