"""Provider schemas"""
from typing import Dict, Any, Literal, List, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field


class ProviderCreate(BaseModel):
    """Create provider request"""
    name: str
    kind: str  # "device_reputation" | "id_blacklist" | "sim_kyc" | ...
    base_url: str
    auth_type: Literal["api_key", "basic", "oauth2", "database"]
    credentials: Dict[str, Any]  # Flexible credentials object
    timeout_ms: int = 1500
    retry_count: int = 1
    rate_limit_rps: int = 10
    enabled: bool = True


class ProviderUpdate(BaseModel):
    """Update provider request"""
    base_url: Optional[str] = None
    credentials: Optional[Dict[str, Any]] = None
    timeout_ms: Optional[int] = None
    retry_count: Optional[int] = None
    rate_limit_rps: Optional[int] = None
    enabled: Optional[bool] = None


class ProviderResponse(BaseModel):
    """Provider response"""
    provider_id: UUID
    name: str
    kind: str
    base_url: str
    auth_type: str
    timeout_ms: int
    retry_count: int
    rate_limit_rps: int
    enabled: bool
    created_at: datetime
    updated_at: datetime


class ProviderTestRequest(BaseModel):
    """Test provider request"""
    payload: Dict[str, Any]


class ProviderTestResponse(BaseModel):
    """Test provider response"""
    success: bool
    features: Dict[str, Any]
    cached: bool = False
    duration_ms: int = 0
    error: str | None = None


class BulkDeleteRequest(BaseModel):
    """Bulk delete request"""
    names: List[str]


class BulkDeleteResponse(BaseModel):
    """Bulk delete response"""
    deleted_count: int
    errors: List[str] = []

