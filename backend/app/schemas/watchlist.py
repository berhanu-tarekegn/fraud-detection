"""Watchlist management schemas"""
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class WatchlistCreate(BaseModel):
    """Create watchlist entry"""
    entity_type: str  # customer_id, device_id, ip_address, email, phone
    entity_value: str
    list_type: str  # blocklist, greylist, whitelist
    reason: str
    created_by: str


class WatchlistUpdate(BaseModel):
    """Update watchlist entry"""
    is_active: Optional[bool] = None
    reason: Optional[str] = None


class WatchlistResponse(BaseModel):
    """Watchlist response"""
    watchlist_id: UUID
    entity_type: str
    entity_value: str
    list_type: str
    reason: str
    is_active: bool
    created_by: str
    created_at: datetime


class WatchlistCheck(BaseModel):
    """Check entity against watchlist"""
    entity_type: str
    entity_value: str


class WatchlistCheckResponse(BaseModel):
    """Watchlist check response"""
    found: bool
    list_type: Optional[str] = None
    reason: Optional[str] = None
    watchlist_id: Optional[UUID] = None


class WatchlistBulkImport(BaseModel):
    """Bulk import watchlist entries"""
    entries: List[WatchlistCreate]

