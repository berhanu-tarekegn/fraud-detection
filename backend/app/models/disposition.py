"""Disposition management models"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Text, Integer, Numeric, Boolean, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.db.base import Base


class Disposition(Base):
    """Case dispositions and resolutions"""
    __tablename__ = "dispositions"

    disposition_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.case_id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    
    # Disposition details
    disposition_type = Column(Text, nullable=False, index=True)  # true_positive, false_positive, unable_to_determine
    disposition_reason = Column(Text, nullable=False)
    
    # Fraud amount
    fraud_amount = Column(Numeric(15, 2), nullable=True)
    
    # Audit
    resolved_by = Column(Text, nullable=False, index=True)
    resolved_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)
    
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "disposition_type IN ('true_positive', 'false_positive', 'unable_to_determine')",
            name="dispositions_type_check"
        ),
    )


class DispositionMetrics(Base):
    """Aggregated disposition metrics for reporting"""
    __tablename__ = "disposition_metrics"

    metric_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Time period
    date = Column(TIMESTAMP, nullable=False, index=True)
    period_type = Column(Text, nullable=False)  # daily, weekly, monthly
    
    # Rule performance
    rule_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    rule_name = Column(Text, nullable=True)
    
    # Metrics
    total_dispositions = Column(Integer, default=0)
    true_positives = Column(Integer, default=0)
    false_positives = Column(Integer, default=0)
    unable_to_determine = Column(Integer, default=0)
    
    precision_rate = Column(Numeric(5, 4), nullable=True)
    false_positive_rate = Column(Numeric(5, 4), nullable=True)
    
    total_fraud_amount = Column(Numeric(15, 2), default=0.0)
    total_recovered = Column(Numeric(15, 2), default=0.0)
    total_loss = Column(Numeric(15, 2), default=0.0)
    
    avg_resolution_time_minutes = Column(Integer, nullable=True)
    
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

