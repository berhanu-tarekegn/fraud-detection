"""
Pydantic schemas for decision requests.
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Any, Dict, Optional
from datetime import datetime


class DecisionRequest(BaseModel):
    """Request schema for fraud decision endpoint."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "transaction_id": "txn_123456789",
                "amount": 1500.50,
                "currency": "USD",
                "merchant_id": "merch_abc123",
                "customer_id": "cust_xyz789",
                "metadata": {
                    "ip_address": "192.168.1.1",
                    "device_id": "device_123",
                    "location": "US-CA"
                }
            }
        }
    )
    
    transaction_id: str = Field(
        ...,
        description="Unique transaction identifier"
    )
    amount: float = Field(
        ...,
        gt=0,
        description="Transaction amount"
    )
    currency: str = Field(
        default="USD",
        description="Transaction currency code"
    )
    merchant_id: Optional[str] = Field(
        None,
        description="Merchant identifier"
    )
    customer_id: Optional[str] = Field(
        None,
        description="Customer identifier"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional transaction metadata"
    )
    timestamp: Optional[datetime] = Field(
        default_factory=datetime.utcnow,
        description="Transaction timestamp"
    )
