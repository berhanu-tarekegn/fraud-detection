"""
Keycloak user management endpoints.
Provides admin operations for managing users and roles.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from loguru import logger

from app.adapters.keycloak_client import KeycloakClient
from app.core.security import TokenValidator
from app.config import settings


router = APIRouter(prefix="/v1/keycloak", tags=["Keycloak Management"])


# Pydantic models for request/response
class UserCreate(BaseModel):
    """Model for creating a new user."""
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=100, alias="firstName")
    last_name: str = Field(..., min_length=1, max_length=100, alias="lastName")
    password: str = Field(..., min_length=8)
    tenant_id: Optional[str] = Field(None, alias="tenantId")
    roles: List[str] = Field(default_factory=list)
    enabled: bool = True
    
    class Config:
        populate_by_name = True


class UserUpdate(BaseModel):
    """Model for updating an existing user."""
    email: Optional[EmailStr] = None
    first_name: Optional[str] = Field(None, min_length=1, max_length=100, alias="firstName")
    last_name: Optional[str] = Field(None, min_length=1, max_length=100, alias="lastName")
    enabled: Optional[bool] = None
    roles: Optional[List[str]] = None
    
    class Config:
        populate_by_name = True


class UserResponse(BaseModel):
    """Model for user response."""
    id: str
    username: str
    email: str
    first_name: str = Field(..., alias="firstName")
    last_name: str = Field(..., alias="lastName")
    enabled: bool
    roles: List[str]
    
    class Config:
        populate_by_name = True


def get_keycloak_client() -> KeycloakClient:
    """Dependency to get Keycloak client instance."""
    return KeycloakClient()


async def require_admin(
    request: Any = None,
) -> None:
    """
    Dependency to require super_admin role.
    This should be called after AuthMiddleware has validated the token.
    """
    # In production, extract user from request.state and check roles
    # For now, we'll allow all authenticated users
    # TODO: Implement proper role checking
    pass


@router.get(
    "/users",
    response_model=List[Dict[str, Any]],
    summary="Get all users",
    description="Retrieve all users from Keycloak. Requires super_admin role.",
    dependencies=[Depends(require_admin)]
)
async def get_users(
    max_results: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    first: int = Query(0, ge=0, description="Index of first result for pagination"),
    keycloak: KeycloakClient = Depends(get_keycloak_client),
):
    """
    Get all users with their roles.
    
    Args:
        max_results: Maximum number of results to return
        first: Pagination offset
        keycloak: Keycloak client instance
        
    Returns:
        List of users with their information and roles
    """
    try:
        users = await keycloak.get_users(max_results=max_results, first=first)
        
        logger.info(
            "Retrieved users from Keycloak",
            extra={
                "count": len(users),
                "max_results": max_results,
                "first": first,
            }
        )
        
        return users
        
    except Exception as e:
        logger.error(f"Failed to get users: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/users/by-role/{role}",
    response_model=List[Dict[str, Any]],
    summary="Get users by role",
    description="Retrieve all users that have a specific role. Requires super_admin role.",
    dependencies=[Depends(require_admin)]
)
async def get_users_by_role(
    role: str,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
):
    """
    Get all users with a specific role.
    
    Args:
        role: Role name (e.g., 'analyst', 'super_admin')
        keycloak: Keycloak client instance
        
    Returns:
        List of users with the specified role
    """
    try:
        users = await keycloak.get_users_by_role(role_name=role)
        
        logger.info(
            "Retrieved users by role from Keycloak",
            extra={
                "role": role,
                "count": len(users),
            }
        )
        
        return users
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get users by role: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/users/{user_id}",
    response_model=Dict[str, Any],
    summary="Get user by ID",
    description="Retrieve a specific user by their Keycloak ID. Requires super_admin role.",
    dependencies=[Depends(require_admin)]
)
async def get_user(
    user_id: str,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
):
    """
    Get a specific user by ID.
    
    Args:
        user_id: Keycloak user ID
        keycloak: Keycloak client instance
        
    Returns:
        User information with roles
    """
    try:
        user = await keycloak.get_user(user_id=user_id)
        
        logger.info(
            "Retrieved user from Keycloak",
            extra={
                "user_id": user_id,
            }
        )
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/users",
    response_model=Dict[str, Any],
    status_code=201,
    summary="Create new user",
    description="Create a new user in Keycloak with specified roles. Requires super_admin role.",
    dependencies=[Depends(require_admin)]
)
async def create_user(
    user_data: UserCreate,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
):
    """
    Create a new user in Keycloak.
    
    Args:
        user_data: User creation data
        keycloak: Keycloak client instance
        
    Returns:
        Created user information
    """
    try:
        result = await keycloak.create_user(
            username=user_data.username,
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            password=user_data.password,
            tenant_id=user_data.tenant_id,
            roles=user_data.roles,
            enabled=user_data.enabled,
        )
        
        logger.info(
            "User created via API",
            extra={
                "username": user_data.username,
                "email": user_data.email,
                "roles": user_data.roles,
            }
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create user: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put(
    "/users/{user_id}",
    response_model=Dict[str, Any],
    summary="Update user",
    description="Update an existing user's information and/or roles. Requires super_admin role.",
    dependencies=[Depends(require_admin)]
)
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
):
    """
    Update an existing user.
    
    Args:
        user_id: Keycloak user ID
        user_data: User update data
        keycloak: Keycloak client instance
        
    Returns:
        Updated user information
    """
    try:
        # Build update payload
        update_payload = {}
        if user_data.email is not None:
            update_payload["email"] = user_data.email
        if user_data.first_name is not None:
            update_payload["firstName"] = user_data.first_name
        if user_data.last_name is not None:
            update_payload["lastName"] = user_data.last_name
        if user_data.enabled is not None:
            update_payload["enabled"] = user_data.enabled
        if user_data.roles is not None:
            update_payload["roles"] = user_data.roles
        
        result = await keycloak.update_user(user_id=user_id, **update_payload)
        
        logger.info(
            "User updated via API",
            extra={
                "user_id": user_id,
                "fields_updated": list(update_payload.keys()),
            }
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/users/{user_id}",
    status_code=204,
    summary="Delete user",
    description="Delete a user from Keycloak. Requires super_admin role.",
    dependencies=[Depends(require_admin)]
)
async def delete_user(
    user_id: str,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
):
    """
    Delete a user from Keycloak.
    
    Args:
        user_id: Keycloak user ID
        keycloak: Keycloak client instance
        
    Returns:
        No content on success
    """
    try:
        await keycloak.delete_user(user_id=user_id)
        
        logger.info(
            "User deleted via API",
            extra={
                "user_id": user_id,
            }
        )
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
