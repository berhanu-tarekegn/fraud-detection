"""Case management service"""
import uuid
import logging
from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.case import Case, CaseNote, CaseActivity
from app.models.disposition import Disposition
from app.schemas.case import CaseCreate, CaseUpdate

logger = logging.getLogger(__name__)


def generate_case_number() -> str:
    """Generate unique case number"""
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    return f"CASE-{timestamp}"


async def create_case(db: Session, case_data: CaseCreate) -> Case:
    """Create case from alert"""
    case = Case(
        alert_id=case_data.alert_id,
        case_number=generate_case_number(),
        case_type=case_data.case_type,
        customer_id=case_data.customer_id,
        status="open",
        priority=case_data.priority,
        created_by=case_data.created_by
    )
    
    db.add(case)
    db.commit()
    db.refresh(case)
    
    # Log activity
    activity = CaseActivity(
        case_id=case.case_id,
        activity_type="created",
        activity_description=f"Case created by {case_data.created_by}",
        performed_by=case_data.created_by
    )
    db.add(activity)
    db.commit()
    
    logger.info(
        "Case created",
        extra={"case_id": str(case.case_id), "case_number": case.case_number}
    )
    
    return case


async def list_cases(
    db: Session,
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    customer_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    current_user_id: Optional[uuid.UUID] = None,
    current_user_role: Optional[str] = None
) -> List[Case]:
    """
    List cases with filters and role-based access control.
    - Analysts see only cases assigned to them
    - Admins and super_admins see all cases
    """
    query = db.query(Case)
    
    # Role-based filtering
    if current_user_role == 'analyst' and current_user_id:
        # Analysts only see cases assigned to them
        query = query.filter(Case.assigned_to == str(current_user_id))
    
    # Additional filters
    if status:
        query = query.filter(Case.status == status)
    if assigned_to:
        query = query.filter(Case.assigned_to == assigned_to)
    if customer_id:
        query = query.filter(Case.customer_id == customer_id)
    
    cases = query.order_by(desc(Case.created_at)).limit(limit).offset(offset).all()
    
    logger.info(
        "Cases listed",
        extra={
            "count": len(cases),
            "role": current_user_role,
            "filtered_for_user": current_user_id if current_user_role == 'analyst' else None
        }
    )
    
    return cases


async def get_case(db: Session, case_id: uuid.UUID) -> Optional[Case]:
    """Get single case"""
    return db.query(Case).filter(Case.case_id == case_id).first()


async def update_case(db: Session, case_id: uuid.UUID, update_data: CaseUpdate, updated_by: str) -> Case:
    """Update case"""
    case = await get_case(db, case_id)
    if not case:
        raise ValueError(f"Case not found: {case_id}")
    
    if update_data.status:
        old_status = case.status
        case.status = update_data.status
        
        # Log status change
        activity = CaseActivity(
            case_id=case_id,
            activity_type="status_changed",
            activity_description=f"Status changed from {old_status} to {update_data.status}",
            performed_by=updated_by
        )
        db.add(activity)
        
        if update_data.status == "resolved":
            case.resolved_at = datetime.utcnow()
    
    if update_data.priority:
        case.priority = update_data.priority
    
    if update_data.assigned_to:
        case.assigned_to = update_data.assigned_to
    
    if update_data.fraud_amount:
        case.fraud_amount = update_data.fraud_amount
    
    case.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(case)
    
    return case


async def assign_case(db: Session, case_id: uuid.UUID, assigned_to: str, assigned_by: str) -> Case:
    """Assign case to user"""
    case = await get_case(db, case_id)
    if not case:
        raise ValueError(f"Case not found: {case_id}")
    
    case.assigned_to = assigned_to
    case.status = "investigating"
    case.updated_at = datetime.utcnow()
    
    # Log assignment
    activity = CaseActivity(
        case_id=case_id,
        activity_type="assigned",
        activity_description=f"Case assigned to {assigned_to}",
        performed_by=assigned_by
    )
    db.add(activity)
    
    db.commit()
    db.refresh(case)
    
    logger.info(
        "Case assigned",
        extra={"case_id": str(case_id), "assigned_to": assigned_to}
    )
    
    return case


async def add_case_note(db: Session, case_id: uuid.UUID, note_text: str, created_by: str) -> CaseNote:
    """Add note to case"""
    note = CaseNote(
        case_id=case_id,
        note_text=note_text,
        created_by=created_by
    )
    
    db.add(note)
    
    # Log activity
    activity = CaseActivity(
        case_id=case_id,
        activity_type="note_added",
        activity_description=f"Note added by {created_by}",
        performed_by=created_by
    )
    db.add(activity)
    
    db.commit()
    db.refresh(note)
    
    return note


async def resolve_case(db: Session, case_id: uuid.UUID, disposition: str, resolved_by: str, fraud_amount: Optional[float] = None) -> Case:
    """Resolve case"""
    case = await get_case(db, case_id)
    if not case:
        raise ValueError(f"Case not found: {case_id}")
    
    case.status = "resolved"
    case.disposition = disposition
    case.resolved_at = datetime.utcnow()
    case.updated_at = datetime.utcnow()
    
    if fraud_amount is not None:
        case.fraud_amount = fraud_amount
    
    # Create disposition record
    # Check if disposition already exists
    existing_disposition = db.query(Disposition).filter(Disposition.case_id == case_id).first()
    if not existing_disposition:
        disposition_record = Disposition(
            case_id=case_id,
            disposition_type=disposition,
            disposition_reason=f"Case resolved as {disposition}",
            fraud_amount=case.fraud_amount,
            resolved_by=resolved_by,
            resolved_at=datetime.utcnow()
        )
        db.add(disposition_record)
    
    # Log resolution
    activity = CaseActivity(
        case_id=case_id,
        activity_type="resolved",
        activity_description=f"Case resolved as {disposition}",
        performed_by=resolved_by
    )
    db.add(activity)
    
    db.commit()
    db.refresh(case)
    
    logger.info(
        "Case resolved",
        extra={"case_id": str(case_id), "disposition": disposition}
    )
    
    return case


async def close_case(db: Session, case_id: uuid.UUID, closed_by: str) -> Case:
    """Close case"""
    case = await get_case(db, case_id)
    if not case:
        raise ValueError(f"Case not found: {case_id}")
    
    case.status = "closed"
    case.updated_at = datetime.utcnow()
    
    # Log closure
    activity = CaseActivity(
        case_id=case_id,
        activity_type="closed",
        activity_description=f"Case closed by {closed_by}",
        performed_by=closed_by
    )
    db.add(activity)
    
    db.commit()
    db.refresh(case)
    
    return case


async def get_case_activities(db: Session, case_id: uuid.UUID) -> List[CaseActivity]:
    """Get case activity timeline"""
    return db.query(CaseActivity).filter(
        CaseActivity.case_id == case_id
    ).order_by(CaseActivity.performed_at).all()


async def get_case_notes(db: Session, case_id: uuid.UUID) -> List[CaseNote]:
    """Get case notes"""
    return db.query(CaseNote).filter(
        CaseNote.case_id == case_id
    ).order_by(CaseNote.created_at).all()


async def get_case_detail(db: Session, case_id: uuid.UUID) -> Optional[dict]:
    """Get case with all related data"""
    case = await get_case(db, case_id)
    if not case:
        return None
    
    # Get notes and activities
    notes = await get_case_notes(db, case_id)
    activities = await get_case_activities(db, case_id)
    
    # Build detailed response
    return {
        "case_id": case.case_id,
        "alert_id": case.alert_id,
        "case_number": case.case_number,
        "case_type": case.case_type,
        "customer_id": case.customer_id,
        "status": case.status,
        "priority": case.priority,
        "assigned_to": case.assigned_to,
        "fraud_amount": case.fraud_amount,
        "disposition": case.disposition,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "resolved_at": case.resolved_at,
        "created_by": case.created_by,
        "notes": [
            {
                "note_id": note.note_id,
                "case_id": note.case_id,
                "note_text": note.note_text,
                "created_by": note.created_by,
                "created_at": note.created_at
            }
            for note in notes
        ],
        "activities": [
            {
                "activity_id": activity.activity_id,
                "activity_type": activity.activity_type,
                "activity_description": activity.activity_description,
                "performed_by": activity.performed_by,
                "performed_at": activity.performed_at
            }
            for activity in activities
        ]
    }

