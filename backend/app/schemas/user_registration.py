"""Schemas for Keycloak-backed user registration flows."""
from typing import Optional, Literal
from pydantic import BaseModel, Field, EmailStr, ConfigDict


class AnalystRegistrationRequest(BaseModel):
    """Request payload for analyst registration via admin."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "jane.analyst",
                "email": "jane.analyst@fraud.com",
                "first_name": "Jane",
                "last_name": "Analyst",
                "password": "SecurePass123!",
                "role": "analyst",
                "team": "Fraud Investigation",
            }
        }
    )

    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    role: Literal["analyst", "senior_analyst", "manager"] = "analyst"
    team: Optional[str] = None


class UserRegistrationRequest(BaseModel):
    """Extended registration payload (reserved for future use)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "john.doe",
                "email": "john.doe@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "password": "SecurePassword123!",
                "tenant_id": "tenant-001",
                "phone_number": "+1234567890",
            }
        }
    )

    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    tenant_id: Optional[str] = None
    phone_number: Optional[str] = None
    address: Optional[str] = None
    date_of_birth: Optional[str] = None
    government_id: Optional[str] = None
    ip_address: Optional[str] = None
    device_fingerprint: Optional[str] = None


class UserRegistrationResponse(BaseModel):
    """Registration response envelope."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "message": "User registered successfully",
                "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "username": "john.doe",
                "email": "john.doe@example.com",
                "tenant_id": "tenant-001",
            }
        }
    )

    status: str
    message: str
    user_id: Optional[str] = None
    username: Optional[str] = None
    email: Optional[str] = None
    tenant_id: Optional[str] = None
    fraud_check_id: Optional[str] = None
    fraud_risk_score: Optional[float] = None
