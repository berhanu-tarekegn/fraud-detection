"""Watchlist management service"""
import uuid
import logging
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.watchlist import Watchlist, WatchlistMatch
from app.schemas.watchlist import WatchlistCreate, WatchlistUpdate

logger = logging.getLogger(__name__)


async def create_watchlist_entry(db: Session, entry_data: WatchlistCreate) -> Watchlist:
    """Add entry to watchlist"""
    entry = Watchlist(
        entity_type=entry_data.entity_type,
        entity_value=entry_data.entity_value,
        list_type=entry_data.list_type,
        reason=entry_data.reason,
        is_active=True,
        created_by=entry_data.created_by
    )
    
    db.add(entry)
    db.commit()
    db.refresh(entry)
    
    logger.info(
        "Watchlist entry created",
        extra={
            "watchlist_id": str(entry.watchlist_id),
            "entity_type": entry_data.entity_type,
            "list_type": entry_data.list_type
        }
    )
    
    return entry


async def check_watchlist(
    db: Session,
    entity_type: str,
    entity_value: str
) -> Optional[Watchlist]:
    """Check if entity is on watchlist"""
    return db.query(Watchlist).filter(
        Watchlist.entity_type == entity_type,
        Watchlist.entity_value == entity_value,
        Watchlist.is_active == True
    ).first()


async def list_watchlists(
    db: Session,
    list_type: Optional[str] = None,
    entity_type: Optional[str] = None,
    is_active: bool = True,
    limit: int = 100,
    offset: int = 0
) -> List[Watchlist]:
    """List watchlist entries"""
    query = db.query(Watchlist).filter(Watchlist.is_active == is_active)
    
    if list_type:
        query = query.filter(Watchlist.list_type == list_type)
    if entity_type:
        query = query.filter(Watchlist.entity_type == entity_type)
    
    return query.limit(limit).offset(offset).all()


async def update_watchlist(
    db: Session,
    watchlist_id: uuid.UUID,
    update_data: WatchlistUpdate
) -> Watchlist:
    """Update watchlist entry"""
    entry = db.query(Watchlist).filter(Watchlist.watchlist_id == watchlist_id).first()
    if not entry:
        raise ValueError(f"Watchlist entry not found: {watchlist_id}")
    
    if update_data.is_active is not None:
        entry.is_active = update_data.is_active
    if update_data.reason:
        entry.reason = update_data.reason
    
    db.commit()
    db.refresh(entry)
    
    return entry


async def delete_watchlist(db: Session, watchlist_id: uuid.UUID):
    """Delete watchlist entry"""
    entry = db.query(Watchlist).filter(Watchlist.watchlist_id == watchlist_id).first()
    if not entry:
        raise ValueError(f"Watchlist entry not found: {watchlist_id}")
    
    db.delete(entry)
    db.commit()
    
    logger.info("Watchlist entry deleted", extra={"watchlist_id": str(watchlist_id)})


async def record_watchlist_match(
    db: Session,
    watchlist_id: uuid.UUID,
    customer_id: Optional[str] = None
) -> WatchlistMatch:
    """Record watchlist match"""
    match = WatchlistMatch(
        watchlist_id=watchlist_id,
        customer_id=customer_id
    )
    
    db.add(match)
    db.commit()
    db.refresh(match)
    
    return match

