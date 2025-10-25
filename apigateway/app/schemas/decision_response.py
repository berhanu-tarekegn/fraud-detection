"""
Pydantic schemas for decision responses.
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Any, Dict, Optional
from datetime import datetime
from enum import Enum


class DecisionStatus(str, Enum):
    """Decision status enumeration."""
    APPROVED = "approved"
    DECLINED = "declined"
    PENDING = "pending"
    REVIEW = "review"
    ERROR = "error"


class DecisionResponse(BaseModel):
    """Response schema for fraud decision endpoint."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "transaction_id": "txn_123456789",
                "decision": "approved",
                "risk_score": 0.23,
                "decision_id": "dec_987654321",
                "timestamp": "2025-10-25T10:30:00Z",
                "reasons": [],
                "metadata": {}
            }
        }
    )
    
    transaction_id: str = Field(
        ...,
        description="Transaction identifier from request"
    )
    decision: DecisionStatus = Field(
        ...,
        description="Fraud decision result"
    )
    risk_score: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Risk score between 0 and 1"
    )
    decision_id: str = Field(
        ...,
        description="Unique decision identifier"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Decision timestamp"
    )
    reasons: Optional[list[str]] = Field(
        default_factory=list,
        description="List of decision reasons or flags"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional decision metadata"
    )


class ErrorResponse(BaseModel):
    """Standard error response schema."""
    
    status: str = Field(
        default="error",
        description="Response status"
    )
    message: str = Field(
        ...,
        description="Error message"
    )
    detail: Optional[str] = Field(
        None,
        description="Additional error details"
    )
    request_id: Optional[str] = Field(
        None,
        description="Request correlation ID"
    )
