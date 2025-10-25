"""Provider models"""
import uuid
from sqlalchemy import Column, Text, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP
from sqlalchemy.sql import func

from app.db.base import Base


class Provider(Base):
    """Providers table"""
    __tablename__ = "providers"
    
    provider_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False, unique=True)
    kind = Column(Text, nullable=False)  # "device_reputation" | "id_blacklist" | "sim_kyc"
    base_url = Column(Text, nullable=False)
    auth_type = Column(Text, nullable=False)  # "api_key" | "basic" | "oauth2"
    credentials = Column(JSONB, nullable=False)  # {api_key:..., client_id:..., token_url:...}
    timeout_ms = Column(Integer, nullable=False, default=1500)
    retry_count = Column(Integer, nullable=False, default=1)
    rate_limit_rps = Column(Integer, nullable=False, default=10)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

