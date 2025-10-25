"""Alert management schemas"""
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field


class AlertCreate(BaseModel):
    """Create alert from evaluation"""
    rule_id: UUID
    rule_name: str
    rule_version: int
    customer_id: str
    tenant_id: Optional[str] = None
    score: int
    decision: str
    reasons: List[str]
    evidence: Dict[str, Any]
    priority: str = "medium"
    alert_source: str = "realtime"


class AlertUpdate(BaseModel):
    """Update alert"""
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_to: Optional[str] = None


class AlertResponse(BaseModel):
    """Alert response"""
    alert_id: UUID
    rule_id: UUID
    rule_name: str
    rule_version: int
    customer_id: str
    tenant_id: Optional[str]
    score: int
    decision: str
    reasons: List[str]
    evidence: Dict[str, Any]
    status: str
    priority: str
    assigned_to: Optional[str]
    assigned_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    reviewed_at: Optional[datetime]
    closed_at: Optional[datetime]


class AlertListItem(BaseModel):
    """Alert list item"""
    alert_id: UUID
    rule_name: str
    customer_id: str
    score: int
    decision: str
    reasons: List[str]
    status: str
    priority: str
    assigned_to: Optional[str]
    created_at: datetime


class AlertNoteCreate(BaseModel):
    """Create alert note"""
    note_text: str
    note_type: str = "comment"
    created_by: str


class AlertTagCreate(BaseModel):
    """Create alert tag"""
    tag_name: str
    tag_value: Optional[str] = None
    created_by: str


class AlertAssign(BaseModel):
    """Assign alert"""
    assigned_to: str


class AlertBulkAssign(BaseModel):
    """Bulk assign alerts"""
    alert_ids: List[UUID]
    assigned_to: str

