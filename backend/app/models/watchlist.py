"""Watchlist management models"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Text, Integer, Boolean, TIMESTAMP, ForeignKey, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.db.base import Base


class Watchlist(Base):
    """Watchlists for blocking or monitoring entities"""
    __tablename__ = "watchlists"

    watchlist_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Entity details
    entity_type = Column(Text, nullable=False, index=True)  # customer_id, device_id, ip_address, email, phone, etc.
    entity_value = Column(Text, nullable=False, index=True)
    
    # Watchlist type
    list_type = Column(Text, nullable=False, index=True)  # blocklist, greylist, whitelist
    
    # Reason
    reason = Column(Text, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    
    # Audit
    created_by = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)

    __table_args__ = (
        CheckConstraint(
            "list_type IN ('blocklist', 'greylist', 'whitelist')",
            name="watchlists_type_check"
        ),
    )


class WatchlistMatch(Base):
    """Watchlist match history"""
    __tablename__ = "watchlist_matches"

    match_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    watchlist_id = Column(UUID(as_uuid=True), ForeignKey("watchlists.watchlist_id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(Text, nullable=True, index=True)
    matched_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, index=True)

