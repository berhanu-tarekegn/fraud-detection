"""Execution models"""
import uuid
from sqlalchemy import Column, Text, Integer, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP
from sqlalchemy.sql import func

from app.db.base import Base


class RuleExecution(Base):
    """Rule executions table"""
    __tablename__ = "rule_executions"
    
    execution_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_id = Column(UUID(as_uuid=True))
    version = Column(Integer)
    trigger_type = Column(Text)
    scheduled_at = Column(TIMESTAMP(timezone=True))
    started_at = Column(TIMESTAMP(timezone=True))
    ended_at = Column(TIMESTAMP(timezone=True))
    status = Column(Text)
    stats_json = Column(JSONB)
    error = Column(Text)
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'canceled')",
            name="rule_executions_status_check"
        ),
    )

