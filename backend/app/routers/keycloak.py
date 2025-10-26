"""Keycloak management endpoints exposed via backend."""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field

from app.core.errors import KeycloakIntegrationError
from app.core.security import require_role
from app.services.keycloak_client import KeycloakClient

router = APIRouter(prefix="/keycloak", tags=["Keycloak Admin"])


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    first_name: str = Field(..., alias="firstName")
    last_name: str = Field(..., alias="lastName")
    password: str = Field(..., min_length=8)
    tenant_id: Optional[str] = Field(None, alias="tenantId")
    roles: List[str] = Field(default_factory=list)
    enabled: bool = True

    class Config:
        populate_by_name = True


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = Field(None, alias="firstName")
    last_name: Optional[str] = Field(None, alias="lastName")
    enabled: Optional[bool] = None
    roles: Optional[List[str]] = None

    class Config:
        populate_by_name = True


def get_keycloak_client() -> KeycloakClient:
    return KeycloakClient()


AdminDependency = Depends(require_role("super_admin", "admin"))


@router.get("/users", dependencies=[AdminDependency])
async def list_users(
    max_results: int = Query(100, ge=1, le=1000),
    first: int = Query(0, ge=0),
    keycloak: KeycloakClient = Depends(get_keycloak_client),
) -> List[Dict[str, Any]]:
    """Return paginated users."""
    try:
        return await keycloak.get_users(max_results=max_results, first=first)
    except KeycloakIntegrationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.get("/users/by-role/{role}", dependencies=[AdminDependency])
async def list_users_by_role(
    role: str,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
) -> List[Dict[str, Any]]:
    """Return users with the specified role."""
    try:
        return await keycloak.get_users_by_role(role_name=role)
    except KeycloakIntegrationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.get("/users/{user_id}", dependencies=[AdminDependency])
async def get_user(
    user_id: str,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
) -> Dict[str, Any]:
    """Return a single user."""
    try:
        return await keycloak.get_user(user_id)
    except KeycloakIntegrationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.post("/users", status_code=status.HTTP_201_CREATED, dependencies=[AdminDependency])
async def create_user(
    payload: UserCreate,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
) -> Dict[str, Any]:
    """Create a new Keycloak user."""
    try:
        return await keycloak.create_user(
            username=payload.username,
            email=payload.email,
            first_name=payload.first_name,
            last_name=payload.last_name,
            password=payload.password,
            tenant_id=payload.tenant_id,
            roles=payload.roles,
            enabled=payload.enabled,
        )
    except KeycloakIntegrationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.put("/users/{user_id}", dependencies=[AdminDependency])
async def update_user(
    user_id: str,
    payload: UserUpdate,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
) -> Dict[str, Any]:
    """Update an existing Keycloak user."""
    update_payload: Dict[str, Any] = {}
    if payload.email is not None:
        update_payload["email"] = payload.email
    if payload.first_name is not None:
        update_payload["firstName"] = payload.first_name
    if payload.last_name is not None:
        update_payload["lastName"] = payload.last_name
    if payload.enabled is not None:
        update_payload["enabled"] = payload.enabled
    if payload.roles is not None:
        update_payload["roles"] = payload.roles

    try:
        return await keycloak.update_user(user_id, **update_payload)
    except KeycloakIntegrationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[AdminDependency])
async def delete_user(
    user_id: str,
    keycloak: KeycloakClient = Depends(get_keycloak_client),
) -> None:
    """Delete a Keycloak user."""
    try:
        await keycloak.delete_user(user_id)
    except KeycloakIntegrationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)
