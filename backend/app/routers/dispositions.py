"""Disposition management API endpoints"""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.schemas.disposition import DispositionCreate, DispositionResponse
from app.services.dispositions import create_disposition, get_disposition, get_disposition_by_case

router = APIRouter(prefix="/dispositions", tags=["dispositions"])


@router.post("", response_model=DispositionResponse, status_code=status.HTTP_201_CREATED)
async def create_disposition_endpoint(
    request: DispositionCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Create disposition for case"""
    try:
        disposition = await create_disposition(db, request)
        return disposition
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{disposition_id}", response_model=DispositionResponse)
async def get_disposition_endpoint(
    disposition_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get disposition by ID"""
    disposition = await get_disposition(db, disposition_id)
    if not disposition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Disposition not found: {disposition_id}"
        )
    return disposition


@router.get("/case/{case_id}", response_model=DispositionResponse)
async def get_disposition_by_case_endpoint(
    case_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get disposition by case ID"""
    disposition = await get_disposition_by_case(db, case_id)
    if not disposition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Disposition not found for case: {case_id}"
        )
    return disposition

