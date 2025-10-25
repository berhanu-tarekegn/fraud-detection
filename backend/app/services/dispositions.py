"""Disposition management service"""
import uuid
import logging
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.disposition import Disposition
from app.schemas.disposition import DispositionCreate

logger = logging.getLogger(__name__)


async def create_disposition(db: Session, disp_data: DispositionCreate) -> Disposition:
    """Create disposition for case"""
    # Check if disposition already exists
    existing = db.query(Disposition).filter(Disposition.case_id == disp_data.case_id).first()
    if existing:
        raise ValueError(f"Disposition already exists for case: {disp_data.case_id}")
    
    disposition = Disposition(
        case_id=disp_data.case_id,
        disposition_type=disp_data.disposition_type,
        disposition_reason=disp_data.disposition_reason,
        fraud_amount=disp_data.fraud_amount,
        resolved_by=disp_data.resolved_by,
        resolved_at=datetime.utcnow()
    )
    
    db.add(disposition)
    db.commit()
    db.refresh(disposition)
    
    logger.info(
        "Disposition created",
        extra={
            "disposition_id": str(disposition.disposition_id),
            "case_id": str(disp_data.case_id),
            "type": disp_data.disposition_type
        }
    )
    
    return disposition


async def get_disposition(db: Session, disposition_id: uuid.UUID) -> Optional[Disposition]:
    """Get disposition by ID"""
    return db.query(Disposition).filter(Disposition.disposition_id == disposition_id).first()


async def get_disposition_by_case(db: Session, case_id: uuid.UUID) -> Optional[Disposition]:
    """Get disposition by case ID"""
    return db.query(Disposition).filter(Disposition.case_id == case_id).first()

