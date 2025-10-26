"""
Authentication endpoints for login and token management.
Provides public endpoints for obtaining Keycloak tokens.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
import httpx
from typing import Optional, List
from jose import jwt

from app.config import settings
from app.core.logging_config import get_logger

logger = get_logger()

router = APIRouter(prefix="/v1/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    """Login request with username and password."""
    username: str = Field(..., description="Username or email")
    password: str = Field(..., description="User password")
    client_id: Optional[str] = Field(None, description="Client ID (defaults to gateway client)")
    scope: Optional[str] = Field("openid profile email", description="OAuth2 scopes")


class TokenResponse(BaseModel):
    """Token response from Keycloak."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: Optional[str] = None
    refresh_expires_in: Optional[int] = None
    scope: Optional[str] = None
    roles: Optional[List[str]] = Field(None, description="User roles extracted from token")
    keycloak_id: Optional[str] = Field(None, description="Keycloak user ID (sub claim)")


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""
    refresh_token: str = Field(..., description="Refresh token from previous login")
    client_id: Optional[str] = Field(None, description="Client ID (defaults to gateway client)")


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest) -> TokenResponse:
    """
    Login with username and password to get access token.
    
    This endpoint authenticates with Keycloak and returns JWT access token.
    
    **Public endpoint - no authentication required.**
    
    Args:
        request: Login credentials
        
    Returns:
        Access token and refresh token
        
    Raises:
        401: Invalid credentials
        500: Authentication service error
    """
    client_id = request.client_id or settings.keycloak_client_id
    
    # Prepare token request
    token_data = {
        "grant_type": "password",
        "client_id": client_id,
        "username": request.username,
        "password": request.password,
        "scope": request.scope,
    }
    
    # Add client secret if configured
    if settings.keycloak_client_secret:
        token_data["client_secret"] = settings.keycloak_client_secret
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.keycloak_token_endpoint,
                data=token_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0,
            )
            
            if response.status_code == 401:
                logger.warning(f"Login failed for user: {request.username}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid username or password",
                )
            
            if response.status_code != 200:
                logger.error(f"Keycloak token error: {response.status_code} - {response.text}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Authentication service error",
                )
            
            token_response = response.json()
            
            # Extract roles and user ID from access token
            roles = []
            keycloak_id = None
            try:
                # Decode without verification just to extract claims (token is already verified by Keycloak)
                access_token = token_response.get("access_token", "")
                decoded = jwt.get_unverified_claims(access_token)
                
                # Extract Keycloak user ID (sub claim)
                keycloak_id = decoded.get("sub")
                
                # Extract roles from realm_access or direct roles claim
                if "realm_access" in decoded and "roles" in decoded["realm_access"]:
                    roles = decoded["realm_access"]["roles"]
                elif "roles" in decoded:
                    roles = decoded["roles"]
                    
            except Exception as e:
                logger.warning(f"Failed to extract claims from token: {str(e)}")
            
            logger.info(f"User logged in successfully: {request.username}, keycloak_id: {keycloak_id}, roles: {roles}")
            
            return TokenResponse(**token_response, roles=roles, keycloak_id=keycloak_id)
            
    except httpx.RequestError as e:
        logger.error(f"Failed to connect to Keycloak: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        )


@router.post("/token", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest) -> TokenResponse:
    """
    Refresh access token using refresh token.
    
    **Public endpoint - no authentication required.**
    
    Args:
        request: Refresh token request
        
    Returns:
        New access token and refresh token
        
    Raises:
        401: Invalid refresh token
        500: Authentication service error
    """
    client_id = request.client_id or settings.keycloak_client_id
    
    # Prepare refresh request
    token_data = {
        "grant_type": "refresh_token",
        "client_id": client_id,
        "refresh_token": request.refresh_token,
    }
    
    # Add client secret if configured
    if settings.keycloak_client_secret:
        token_data["client_secret"] = settings.keycloak_client_secret
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.keycloak_token_endpoint,
                data=token_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0,
            )
            
            if response.status_code == 400:
                logger.warning("Token refresh failed: invalid refresh token")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired refresh token",
                )
            
            if response.status_code != 200:
                logger.error(f"Keycloak refresh error: {response.status_code} - {response.text}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Authentication service error",
                )
            
            token_response = response.json()
            logger.info("Token refreshed successfully")
            
            return TokenResponse(**token_response)
            
    except httpx.RequestError as e:
        logger.error(f"Failed to connect to Keycloak: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        )


@router.post("/logout")
async def logout(refresh_token: str) -> dict:
    """
    Logout and revoke refresh token.
    
    **Public endpoint - no authentication required.**
    
    Args:
        refresh_token: Refresh token to revoke
        
    Returns:
        Success message
    """
    # Prepare logout request
    logout_data = {
        "client_id": settings.keycloak_client_id,
        "refresh_token": refresh_token,
    }
    
    if settings.keycloak_client_secret:
        logout_data["client_secret"] = settings.keycloak_client_secret
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.keycloak_issuer}/protocol/openid-connect/logout",
                data=logout_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0,
            )
            
            if response.status_code == 204:
                logger.info("User logged out successfully")
                return {"status": "success", "message": "Logged out successfully"}
            
            logger.warning(f"Logout returned status: {response.status_code}")
            return {"status": "success", "message": "Logged out"}
            
    except httpx.RequestError as e:
        logger.error(f"Failed to connect to Keycloak for logout: {str(e)}")
        # Return success even if Keycloak is unavailable
        return {"status": "success", "message": "Logged out (local only)"}
