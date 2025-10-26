"""Watchlist management API endpoints"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.schemas.watchlist import (
    WatchlistCreate, WatchlistUpdate, WatchlistResponse,
    WatchlistCheck, WatchlistCheckResponse, WatchlistBulkImport
)
from app.services.watchlists import (
    create_watchlist_entry, check_watchlist, list_watchlists,
    update_watchlist, delete_watchlist, record_watchlist_match
)

router = APIRouter(prefix="/watchlists", tags=["watchlists"])


@router.post("", response_model=WatchlistResponse, status_code=status.HTTP_201_CREATED)
async def create_watchlist_endpoint(
    request: WatchlistCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Add entry to watchlist"""
    try:
        entry = await create_watchlist_entry(db, request)
        return entry
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("", response_model=List[WatchlistResponse])
async def list_watchlists_endpoint(
    list_type: Optional[str] = None,
    entity_type: Optional[str] = None,
    is_active: bool = True,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """List watchlist entries"""
    try:
        entries = await list_watchlists(db, list_type, entity_type, is_active, limit, offset)
        return entries
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/{watchlist_id}", response_model=WatchlistResponse)
async def update_watchlist_endpoint(
    watchlist_id: UUID,
    request: WatchlistUpdate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Update watchlist entry"""
    try:
        entry = await update_watchlist(db, watchlist_id, request)
        return entry
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_watchlist_endpoint(
    watchlist_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Delete watchlist entry"""
    try:
        await delete_watchlist(db, watchlist_id)
        return None
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/check", response_model=WatchlistCheckResponse)
async def check_watchlist_endpoint(
    request: WatchlistCheck,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Check if entity is on watchlist"""
    try:
        entry = await check_watchlist(db, request.entity_type, request.entity_value)
        if entry:
            await record_watchlist_match(db, entry.watchlist_id)
            return WatchlistCheckResponse(
                found=True,
                list_type=entry.list_type,
                reason=entry.reason,
                watchlist_id=entry.watchlist_id
            )
        return WatchlistCheckResponse(found=False)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/bulk/import")
async def bulk_import_watchlists_endpoint(
    request: WatchlistBulkImport,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Bulk import watchlist entries"""
    created = []
    errors = []
    
    for entry_data in request.entries:
        try:
            entry = await create_watchlist_entry(db, entry_data)
            created.append(str(entry.watchlist_id))
        except Exception as e:
            errors.append(f"{entry_data.entity_value}: {str(e)}")
    
    return {"created_count": len(created), "errors": errors}

