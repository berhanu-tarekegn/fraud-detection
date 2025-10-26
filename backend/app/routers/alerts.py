"""Alert management API endpoints"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.schemas.alert import (
    AlertCreate, AlertResponse, AlertUpdate, AlertListItem,
    AlertNoteCreate, AlertTagCreate, AlertAssign, AlertBulkAssign
)
from app.services.alerts import (
    create_alert, list_alerts, get_alert, update_alert,
    assign_alert, add_alert_note, add_alert_tag, close_alert
)

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.post("", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert_endpoint(
    request: AlertCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Create alert from evaluation"""
    try:
        alert = await create_alert(db, request)
        return alert
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("", response_model=List[AlertListItem])
async def list_alerts_endpoint(
    status_filter: Optional[str] = Query(None, alias="status"),
    assigned_to: Optional[str] = None,
    customer_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List alerts with filters and role-based access control.
    - Analysts see only alerts assigned to them
    - Admins and super_admins see all alerts
    """
    try:
        alerts = await list_alerts(
            db, 
            status_filter, 
            assigned_to, 
            customer_id, 
            limit, 
            offset,
            current_user_id=user.get('user_id'),
            current_user_role=user.get('role')
        )
        return [AlertListItem(
            alert_id=a.alert_id,
            rule_name=a.rule_name,
            customer_id=a.customer_id,
            score=a.score,
            decision=a.decision,
            reasons=a.reasons,
            status=a.status,
            priority=a.priority,
            assigned_to=a.assigned_to,
            created_at=a.created_at
        ) for a in alerts]
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert_endpoint(
    alert_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get alert by ID"""
    alert = await get_alert(db, alert_id)
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Alert not found: {alert_id}")
    return alert


@router.put("/{alert_id}", response_model=AlertResponse)
async def update_alert_endpoint(
    alert_id: UUID,
    request: AlertUpdate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Update alert"""
    try:
        alert = await update_alert(db, alert_id, request)
        return alert
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{alert_id}/assign", response_model=AlertResponse)
async def assign_alert_endpoint(
    alert_id: UUID,
    request: AlertAssign,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Assign alert to user"""
    try:
        # Validate that assigned user exists in backend
        from app.models.user import User
        assigned_user = db.query(User).filter(User.user_id == request.assigned_to).first()
        if not assigned_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=f"User with ID {request.assigned_to} not found in system"
            )
        
        alert = await assign_alert(db, alert_id, request.assigned_to)
        return alert
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/{alert_id}/notes")
async def add_alert_note_endpoint(
    alert_id: UUID,
    request: AlertNoteCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Add note to alert"""
    try:
        note = await add_alert_note(db, alert_id, request.note_text, request.created_by)
        return {"note_id": note.note_id, "message": "Note added successfully"}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{alert_id}/tags")
async def add_alert_tag_endpoint(
    alert_id: UUID,
    request: AlertTagCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Add tag to alert"""
    try:
        tag = await add_alert_tag(db, alert_id, request.tag_name, request.tag_value, request.created_by)
        return {"tag_id": tag.tag_id, "message": "Tag added successfully"}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.patch("/{alert_id}/close", response_model=AlertResponse)
async def close_alert_endpoint(
    alert_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Close alert"""
    try:
        alert = await close_alert(db, alert_id)
        return alert
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/bulk/assign")
async def bulk_assign_alerts_endpoint(
    request: AlertBulkAssign,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Bulk assign alerts"""
    assigned = []
    errors = []
    
    for alert_id in request.alert_ids:
        try:
            await assign_alert(db, alert_id, request.assigned_to)
            assigned.append(str(alert_id))
        except Exception as e:
            errors.append(f"{alert_id}: {str(e)}")
    
    return {"assigned_count": len(assigned), "errors": errors}

