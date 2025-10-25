"""Rule-related models"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Boolean, Integer, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP
from sqlalchemy.sql import func

from app.db.base import Base


class RuleRegistry(Base):
    """Rule registry table"""
    __tablename__ = "rule_registry"
    
    rule_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False)
    owner = Column(Text, nullable=False)
    tenant_scope = Column(JSONB, nullable=False)  # ["*"] or ["BANK_A",...]
    status = Column(
        Text,
        nullable=False,
        default="draft"
    )
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'published', 'paused')",
            name="rule_registry_status_check"
        ),
    )


class RuleVersion(Base):
    """Rule versions table"""
    __tablename__ = "rule_versions"
    
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rule_registry.rule_id"), primary_key=True)
    version = Column(Integer, primary_key=True, nullable=False)
    dsl = Column(JSONB, nullable=False)  # user-provided DSL
    jsonlogic = Column(JSONB)  # compiled form (MVP)
    created_by = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=False)


class RuleSchedule(Base):
    """Rule schedules table"""
    __tablename__ = "rule_schedules"
    
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rule_versions.rule_id"), primary_key=True)
    version = Column(Integer, ForeignKey("rule_versions.version"), primary_key=True)
    mode = Column(Text, nullable=False)
    cron_expr = Column(Text)
    timezone = Column(Text, default="Africa/Addis_Ababa")
    backfill_window = Column(Text)  # Using Text for interval representation
    max_runtime_s = Column(Integer, default=900)
    
    __table_args__ = (
        CheckConstraint(
            "mode IN ('cron', 'event', 'on_demand')",
            name="rule_schedules_mode_check"
        ),
    )

