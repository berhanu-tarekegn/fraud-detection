"""Authentication schemas for Keycloak-backed login."""
from typing import Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Login request with username/password."""
    username: str = Field(..., description="Username or email")
    password: str = Field(..., description="User password")
    client_id: Optional[str] = Field(None, description="Override Keycloak client ID")
    scope: Optional[str] = Field("openid profile email", description="OAuth2 scopes")


class TokenResponse(BaseModel):
    """Token response returned by Keycloak."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_expires_in: Optional[int] = None
    refresh_token: Optional[str] = None
    scope: Optional[str] = None
    role: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""
    refresh_token: str = Field(..., description="Refresh token issued during login")
    client_id: Optional[str] = Field(None, description="Override Keycloak client ID")
