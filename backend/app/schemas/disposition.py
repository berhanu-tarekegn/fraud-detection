"""Disposition management schemas"""
from typing import Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel


class DispositionCreate(BaseModel):
    """Create disposition"""
    case_id: UUID
    disposition_type: str  # true_positive, false_positive, unable_to_determine
    disposition_reason: str
    fraud_amount: Optional[Decimal] = None
    resolved_by: str


class DispositionResponse(BaseModel):
    """Disposition response"""
    disposition_id: UUID
    case_id: UUID
    disposition_type: str
    disposition_reason: str
    fraud_amount: Optional[Decimal]
    resolved_by: str
    resolved_at: datetime
    created_at: datetime


class DispositionMetricsResponse(BaseModel):
    """Disposition metrics response"""
    date: datetime
    period_type: str
    rule_id: Optional[UUID]
    total_dispositions: int
    true_positives: int
    false_positives: int
    precision_rate: Optional[Decimal]

