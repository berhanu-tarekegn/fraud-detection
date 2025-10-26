"""Authentication endpoints that proxy to Keycloak."""
import logging

import httpx
from fastapi import APIRouter, HTTPException, status
from jose import jwt

from app.core.config import settings
from app.core.security import extract_roles
from app.schemas.auth import LoginRequest, TokenResponse, RefreshTokenRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_login_payload(request: LoginRequest) -> dict:
    client_id = request.client_id or settings.KEYCLOAK_CLIENT_ID
    payload = {
        "grant_type": "password",
        "client_id": client_id,
        "username": request.username,
        "password": request.password,
    }
    if request.scope:
        payload["scope"] = request.scope
    if settings.KEYCLOAK_CLIENT_SECRET:
        payload["client_secret"] = settings.KEYCLOAK_CLIENT_SECRET
    return payload


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest) -> TokenResponse:
    """Authenticate against Keycloak and return the OAuth tokens."""
    data = _build_login_payload(request)

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.keycloak_token_endpoint,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0,
            )
    except httpx.RequestError as exc:  # pragma: no cover - network failure
        logger.error("Unable to connect to Keycloak: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        ) from exc

    if response.status_code == 401:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if response.status_code != 200:
        logger.error("Keycloak login error %s: %s", response.status_code, response.text)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service error",
        )

    token_payload = response.json()

    role_value = None
    try:
        claims = jwt.get_unverified_claims(token_payload.get("access_token", ""))
        roles = extract_roles(claims)
        role_value = roles[0] if roles else None
    except Exception as exc:  # pragma: no cover - best effort role detection
        logger.debug("Failed to extract role from access token: %s", exc)

    return TokenResponse(**token_payload, role=role_value)


@router.post("/token", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest) -> TokenResponse:
    """Refresh an existing access token."""
    client_id = request.client_id or settings.KEYCLOAK_CLIENT_ID
    data = {
        "grant_type": "refresh_token",
        "client_id": client_id,
        "refresh_token": request.refresh_token,
    }
    if settings.KEYCLOAK_CLIENT_SECRET:
        data["client_secret"] = settings.KEYCLOAK_CLIENT_SECRET

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.keycloak_token_endpoint,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0,
            )
    except httpx.RequestError as exc:  # pragma: no cover
        logger.error("Unable to refresh Keycloak token: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        ) from exc

    if response.status_code in (400, 401):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    if response.status_code != 200:
        logger.error("Keycloak refresh error %s: %s", response.status_code, response.text)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service error",
        )

    return TokenResponse(**response.json())


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(refresh_token: str) -> None:
    """Revoke a refresh token in Keycloak."""
    logout_endpoint = f"{settings.keycloak_issuer}/protocol/openid-connect/logout"
    data = {
        "client_id": settings.KEYCLOAK_CLIENT_ID,
        "refresh_token": refresh_token,
    }
    if settings.KEYCLOAK_CLIENT_SECRET:
        data["client_secret"] = settings.KEYCLOAK_CLIENT_SECRET

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                logout_endpoint,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0,
            )
        if response.status_code not in (200, 204):
            logger.warning("Keycloak logout responded with %s: %s", response.status_code, response.text)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to revoke refresh token",
            )
    except httpx.RequestError as exc:  # pragma: no cover
        logger.error("Unable to reach Keycloak during logout: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        ) from exc
