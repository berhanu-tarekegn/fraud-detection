"""
Pydantic schemas for user registration.
"""
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import Optional, Literal


class AnalystRegistrationRequest(BaseModel):
    """Request schema for analyst registration by admin."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "jane.analyst",
                "email": "jane.analyst@fraud.com",
                "first_name": "Jane",
                "last_name": "Analyst",
                "password": "SecurePass123!",
                "role": "analyst",
                "team": "Fraud Investigation"
            }
        }
    )
    
    # User credentials
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Unique username"
    )
    email: EmailStr = Field(
        ...,
        description="Email address"
    )
    password: str = Field(
        ...,
        min_length=8,
        description="User password (min 8 characters)"
    )
    
    # Personal information
    first_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="First name"
    )
    last_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Last name"
    )
    
    # Role and team
    role: Literal["analyst", "senior_analyst", "manager"] = Field(
        default="analyst",
        description="User role"
    )
    team: Optional[str] = Field(
        None,
        description="Team assignment"
    )


class UserRegistrationRequest(BaseModel):
    """Request schema for user registration with fraud check."""
    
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
                "address": "123 Main St, City, Country",
                "date_of_birth": "1990-01-01",
                "government_id": "ABC123456"
            }
        }
    )
    
    # User credentials
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Unique username"
    )
    email: EmailStr = Field(
        ...,
        description="Email address"
    )
    password: str = Field(
        ...,
        min_length=8,
        description="User password (min 8 characters)"
    )
    
    # Personal information
    first_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="First name"
    )
    last_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Last name"
    )
    
    # Optional tenant
    tenant_id: Optional[str] = Field(
        None,
        description="Tenant identifier (auto-assigned if not provided)"
    )
    
    # Fraud check data
    phone_number: Optional[str] = Field(
        None,
        description="Phone number for verification"
    )
    address: Optional[str] = Field(
        None,
        description="Physical address"
    )
    date_of_birth: Optional[str] = Field(
        None,
        description="Date of birth (YYYY-MM-DD)"
    )
    government_id: Optional[str] = Field(
        None,
        description="Government ID or passport number"
    )
    ip_address: Optional[str] = Field(
        None,
        description="IP address (auto-detected if not provided)"
    )
    device_fingerprint: Optional[str] = Field(
        None,
        description="Device fingerprint for fraud detection"
    )


class UserRegistrationResponse(BaseModel):
    """Response schema for user registration."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "message": "User registered successfully",
                "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "username": "john.doe",
                "email": "john.doe@example.com",
                "tenant_id": "tenant-001",
                "fraud_check_id": "fraud_check_xyz123",
                "fraud_risk_score": 0.15
            }
        }
    )
    
    status: str = Field(
        ...,
        description="Registration status (success/rejected)"
    )
    message: str = Field(
        ...,
        description="Status message"
    )
    user_id: Optional[str] = Field(
        None,
        description="Created user ID (if successful)"
    )
    username: Optional[str] = Field(
        None,
        description="Username"
    )
    email: Optional[str] = Field(
        None,
        description="Email address"
    )
    tenant_id: Optional[str] = Field(
        None,
        description="Assigned tenant ID"
    )
    fraud_check_id: Optional[str] = Field(
        None,
        description="Fraud check decision ID"
    )
    fraud_risk_score: Optional[float] = Field(
        None,
        description="Fraud risk score (0-1)"
    )
    rejection_reasons: Optional[list[str]] = Field(
        None,
        description="Reasons for rejection (if rejected)"
    )
