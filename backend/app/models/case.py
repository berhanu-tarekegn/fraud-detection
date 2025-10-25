"""Case management models"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Text, Integer, Numeric, Boolean, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db.base import Base


class Case(Base):
    """Investigation cases"""
    __tablename__ = "cases"

    case_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.alert_id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Case details
    case_number = Column(Text, unique=True, nullable=False, index=True)
    case_type = Column(Text, nullable=False)  # transaction_fraud, account_takeover, identity_theft, etc.
    
    # Entity information
    customer_id = Column(Text, nullable=False, index=True)
    
    # Case management
    status = Column(Text, nullable=False, default="open", index=True)  # open, investigating, resolved, closed
    priority = Column(Text, nullable=False, default="medium")  # low, medium, high, critical
    
    # Assignment
    assigned_to = Column(Text, nullable=True, index=True)
    
    # Financial impact
    fraud_amount = Column(Numeric(15, 2), nullable=True)
    
    # Resolution
    disposition = Column(Text, nullable=True)  # true_positive, false_positive, unable_to_determine
    
    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(TIMESTAMP, nullable=True)
    
    # Audit
    created_by = Column(Text, nullable=False)
    
    # Relationships
    alert = relationship("Alert", back_populates="cases")
    notes = relationship("CaseNote", back_populates="case", cascade="all, delete-orphan")
    activities = relationship("CaseActivity", back_populates="case", cascade="all, delete-orphan")
    attachments = relationship("CaseAttachment", back_populates="case", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'investigating', 'resolved', 'closed')",
            name="cases_status_check"
        ),
    )


class CaseNote(Base):
    """Notes on cases"""
    __tablename__ = "case_notes"

    note_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.case_id", ondelete="CASCADE"), nullable=False, index=True)
    
    note_text = Column(Text, nullable=False)
    created_by = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    
    # Relationships
    case = relationship("Case", back_populates="notes")


class CaseActivity(Base):
    """Activity log for cases"""
    __tablename__ = "case_activities"

    activity_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.case_id", ondelete="CASCADE"), nullable=False, index=True)
    
    activity_type = Column(Text, nullable=False)  # created, assigned, status_changed, note_added, etc.
    activity_description = Column(Text, nullable=False)
    
    performed_by = Column(Text, nullable=False)
    performed_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)
    
    # Relationships
    case = relationship("Case", back_populates="activities")


class CaseAttachment(Base):
    """Attachments on cases"""
    __tablename__ = "case_attachments"

    attachment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.case_id", ondelete="CASCADE"), nullable=False, index=True)
    
    file_name = Column(Text, nullable=False)
    file_type = Column(Text, nullable=False)
    file_size = Column(Integer, nullable=False)
    file_path = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    
    uploaded_by = Column(Text, nullable=False)
    uploaded_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    
    # Relationships
    case = relationship("Case", back_populates="attachments")

