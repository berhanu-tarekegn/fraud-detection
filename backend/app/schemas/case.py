"""Case management schemas"""
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel


class CaseCreate(BaseModel):
    """Create case"""
    alert_id: UUID
    case_type: str
    customer_id: str
    priority: str = "medium"
    created_by: str


class CaseUpdate(BaseModel):
    """Update case"""
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_to: Optional[str] = None
    fraud_amount: Optional[Decimal] = None


class CaseResponse(BaseModel):
    """Case response"""
    case_id: UUID
    alert_id: UUID
    case_number: str
    case_type: str
    customer_id: str
    status: str
    priority: str
    assigned_to: Optional[str]
    fraud_amount: Optional[Decimal]
    disposition: Optional[str]
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime]
    created_by: str


class CaseListItem(BaseModel):
    """Case list item"""
    case_id: UUID
    case_number: str
    case_type: str
    customer_id: str
    status: str
    priority: str
    assigned_to: Optional[str]
    created_at: datetime


class CaseNoteCreate(BaseModel):
    """Create case note"""
    note_text: str
    created_by: str


class CaseActivityResponse(BaseModel):
    """Case activity response"""
    activity_id: UUID
    activity_type: str
    activity_description: str
    performed_by: str
    performed_at: datetime


class CaseResolve(BaseModel):
    """Resolve case"""
    disposition: str
    fraud_amount: Optional[Decimal] = None
    resolved_by: str


class CaseNoteResponse(BaseModel):
    """Case note response"""
    note_id: UUID
    case_id: UUID
    note_text: str
    created_by: str
    created_at: datetime


class CaseDetailResponse(BaseModel):
    """Detailed case response with related data"""
    case_id: UUID
    alert_id: UUID
    case_number: str
    case_type: str
    customer_id: str
    status: str
    priority: str
    assigned_to: Optional[str]
    fraud_amount: Optional[Decimal]
    disposition: Optional[str]
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime]
    created_by: str
    notes: List['CaseNoteResponse'] = []
    activities: List['CaseActivityResponse'] = []


class CaseAssign(BaseModel):
    """Assign case"""
    assigned_to: str
    assigned_by: str

