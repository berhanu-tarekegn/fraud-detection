"""Provider call audit model"""
from sqlalchemy import Column, Text, Integer, Boolean, BigInteger, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP
from sqlalchemy.sql import func

from app.db.base import Base


class ProviderCall(Base):
    """Provider calls audit table"""
    __tablename__ = "provider_calls"
    
    call_id = Column(BigInteger, primary_key=True, autoincrement=True)
    provider_id = Column(UUID(as_uuid=True), ForeignKey("providers.provider_id"), nullable=False)
    correlation_id = Column(Text)
    endpoint = Column(Text)
    request_payload = Column(JSONB)
    response_status = Column(Integer)
    response_body = Column(JSONB)
    duration_ms = Column(Integer)
    cached = Column(Boolean, default=False)
    error = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

