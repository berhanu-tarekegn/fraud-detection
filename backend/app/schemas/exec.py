"""Execution schemas"""
from typing import Dict, Any, Literal
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class ExecutionResponse(BaseModel):
    """Execution response"""
    execution_id: UUID
    rule_id: UUID
    version: int
    trigger_type: str
    status: Literal["queued", "running", "succeeded", "failed", "canceled"]
    scheduled_at: datetime | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    stats_json: Dict[str, Any] | None = None
    error: str | None = None

