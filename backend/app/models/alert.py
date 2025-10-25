"""Alert management models"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Text, Integer, Boolean, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db.base import Base


class Alert(Base):
    """Alerts generated from rule evaluations"""
    __tablename__ = "alerts"

    alert_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rule_registry.rule_id"), nullable=False)
    rule_name = Column(Text, nullable=False)
    rule_version = Column(Integer, nullable=False)
    
    # Entity information
    customer_id = Column(Text, nullable=False, index=True)
    tenant_id = Column(Text, nullable=True, index=True)
    
    # Evaluation results
    score = Column(Integer, nullable=False)
    decision = Column(Text, nullable=False)  # allow, step_up, hold, block
    reasons = Column(JSONB, nullable=False, default=list)
    evidence = Column(JSONB, nullable=False, default=dict)
    
    # Alert management
    status = Column(Text, nullable=False, default="open", index=True)  # open, assigned, reviewing, closed
    priority = Column(Text, nullable=False, default="medium")  # low, medium, high, critical
    assigned_to = Column(Text, nullable=True, index=True)
    assigned_at = Column(TIMESTAMP, nullable=True)
    
    # Alert metadata
    alert_source = Column(Text, default="realtime")  # realtime, batch, backtest
    is_duplicate = Column(Boolean, default=False)
    duplicate_of = Column(UUID(as_uuid=True), nullable=True)
    
    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    reviewed_at = Column(TIMESTAMP, nullable=True)
    closed_at = Column(TIMESTAMP, nullable=True)
    
    # Relationships
    cases = relationship("Case", back_populates="alert", cascade="all, delete-orphan")


class AlertNote(Base):
    """Notes on alerts"""
    __tablename__ = "alert_notes"

    note_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.alert_id", ondelete="CASCADE"), nullable=False)
    
    note_text = Column(Text, nullable=False)
    note_type = Column(Text, default="comment")  # comment, system, escalation
    
    created_by = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)


class AlertTag(Base):
    """Tags for categorizing alerts"""
    __tablename__ = "alert_tags"

    tag_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.alert_id", ondelete="CASCADE"), nullable=False)
    
    tag_name = Column(Text, nullable=False, index=True)
    tag_value = Column(Text, nullable=True)
    
    created_by = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)

