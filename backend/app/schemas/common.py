"""Common schemas"""
from typing import Dict, Any
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = "healthy"
    app_name: str
    version: str = "0.1.0"


class ErrorResponse(BaseModel):
    """Error response"""
    detail: str
    error_type: str | None = None

