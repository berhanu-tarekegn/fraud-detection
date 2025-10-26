"""User management schemas"""
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    """Create user"""
    keycloak_id: Optional[str] = None
    username: str
    email: EmailStr
    full_name: str
    password: str
    role: str = "analyst"
    team: Optional[str] = None


class UserSyncRequest(BaseModel):
    """Sync user from Keycloak to backend database"""
    keycloak_id: str
    username: str
    email: EmailStr
    first_name: str
    last_name: str
    role: str = "analyst"
    tenant_id: Optional[str] = None
    enabled: bool = True


class UserLogin(BaseModel):
    """User login"""
    username: str
    password: str


class UserResponse(BaseModel):
    """User response"""
    user_id: UUID
    username: str
    email: str
    full_name: str
    role: str
    team: Optional[str]
    is_active: bool
    last_login_at: Optional[datetime]
    created_at: datetime


class UserUpdate(BaseModel):
    """Update user"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    team: Optional[str] = None
    is_active: Optional[bool] = None


class UserActivityResponse(BaseModel):
    """User activity response"""
    activity_id: UUID
    activity_type: str
    activity_description: str
    performed_at: datetime


class LoginResponse(BaseModel):
    """Login response"""
    user_id: UUID
    username: str
    full_name: str
    role: str
    api_key: str

