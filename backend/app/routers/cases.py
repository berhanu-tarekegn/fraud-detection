"""Case management API endpoints"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.models.user import User
from app.schemas.case import (
    CaseCreate, CaseResponse, CaseUpdate, CaseListItem,
    CaseNoteCreate, CaseResolve, CaseActivityResponse,
    CaseNoteResponse, CaseDetailResponse, CaseAssign
)
from app.services.cases import (
    create_case, list_cases, get_case, update_case,
    assign_case, add_case_note, resolve_case, close_case,
    get_case_activities, get_case_notes, get_case_detail
)

router = APIRouter(prefix="/cases", tags=["cases"])


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
async def create_case_endpoint(
    request: CaseCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Create case from alert"""
    try:
        case = await create_case(db, request)
        return case
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("", response_model=List[CaseListItem])
async def list_cases_endpoint(
    status_filter: Optional[str] = Query(None, alias="status"),
    assigned_to: Optional[str] = None,
    customer_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List cases with filters and role-based access control.
    - Analysts see only cases assigned to them
    - Admins see all cases
    """
    try:
        # Extract user_id and role from current user
        current_user_id = user.get("user_id")
        current_user_role = user.get("role")
        
        cases = await list_cases(
            db, 
            status_filter, 
            assigned_to, 
            customer_id, 
            limit, 
            offset,
            current_user_id=current_user_id,
            current_user_role=current_user_role
        )
        return [CaseListItem(
            case_id=c.case_id,
            case_number=c.case_number,
            case_type=c.case_type,
            customer_id=c.customer_id,
            status=c.status,
            priority=c.priority,
            assigned_to=c.assigned_to,
            created_at=c.created_at
        ) for c in cases]
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{case_id}", response_model=CaseDetailResponse)
async def get_case_endpoint(
    case_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get case by ID with all related data"""
    case = await get_case_detail(db, case_id)
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Case not found: {case_id}")
    return case


@router.put("/{case_id}", response_model=CaseResponse)
async def update_case_endpoint(
    case_id: UUID,
    request: CaseUpdate,
    updated_by: str = Query(...),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Update case"""
    try:
        case = await update_case(db, case_id, request, updated_by)
        return case
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/{case_id}/assign", response_model=CaseResponse)
async def assign_case_endpoint(
    case_id: UUID,
    request: CaseAssign,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Assign case to user"""
    try:
        # Validate that assigned user exists in backend
        assigned_user = db.query(User).filter(User.user_id == request.assigned_to).first()
        if not assigned_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=f"User with ID {request.assigned_to} not found in system"
            )
        
        case = await assign_case(db, case_id, request.assigned_to, request.assigned_by)
        return case
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/{case_id}/notes")
async def add_case_note_endpoint(
    case_id: UUID,
    request: CaseNoteCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Add note to case"""
    try:
        note = await add_case_note(db, case_id, request.note_text, request.created_by)
        return {"note_id": note.note_id, "message": "Note added successfully"}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{case_id}/resolve", response_model=CaseResponse)
async def resolve_case_endpoint(
    case_id: UUID,
    request: CaseResolve,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Resolve case"""
    try:
        case = await resolve_case(db, case_id, request.disposition, request.resolved_by, request.fraud_amount)
        return case
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/{case_id}/close", response_model=CaseResponse)
async def close_case_endpoint(
    case_id: UUID,
    closed_by: str = Query(...),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Close case"""
    try:
        case = await close_case(db, case_id, closed_by)
        return case
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/{case_id}/timeline", response_model=List[CaseActivityResponse])
async def get_case_timeline_endpoint(
    case_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get case activity timeline"""
    try:
        activities = await get_case_activities(db, case_id)
        return activities
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{case_id}/notes", response_model=List[CaseNoteResponse])
async def get_case_notes_endpoint(
    case_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get case notes"""
    try:
        notes = await get_case_notes(db, case_id)
        return notes
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

