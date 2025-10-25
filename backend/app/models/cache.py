"""Feature cache model"""
from sqlalchemy import Column, Text, Index
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP
from sqlalchemy.sql import func

from app.db.base import Base


class FeatureCache(Base):
    """Feature cache table"""
    __tablename__ = "feature_cache"
    
    cache_key = Column(Text, primary_key=True)
    features = Column(JSONB, nullable=False)
    expires_at = Column(TIMESTAMP(timezone=True), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("feature_cache_exp_idx", "expires_at"),
    )

