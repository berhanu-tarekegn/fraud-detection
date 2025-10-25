"""Match index model"""
from sqlalchemy import Column, Text, Boolean, Numeric
from sqlalchemy.dialects.postgresql import UUID, TIMESTAMP

from app.db.base import Base


class RuleMatchIndex(Base):
    """Global rule match index"""
    __tablename__ = "rule_match_index"
    
    customer_id = Column(Text, primary_key=True)
    tenant_id = Column(Text, primary_key=True)
    rule_id = Column(UUID(as_uuid=True), primary_key=True)
    rule_score = Column(Numeric)
    is_current = Column(Boolean)
    last_matched_at = Column(TIMESTAMP(timezone=True))

