"""Alert management service"""
import uuid
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.alert import Alert, AlertNote, AlertTag
from app.schemas.alert import AlertCreate, AlertUpdate

logger = logging.getLogger(__name__)


async def create_alert(db: Session, alert_data: AlertCreate) -> Alert:
    """Create alert from evaluation result"""
    alert = Alert(
        rule_id=alert_data.rule_id,
        rule_name=alert_data.rule_name,
        rule_version=alert_data.rule_version,
        customer_id=alert_data.customer_id,
        tenant_id=alert_data.tenant_id,
        score=alert_data.score,
        decision=alert_data.decision,
        reasons=alert_data.reasons,
        evidence=alert_data.evidence,
        status="open",
        priority=alert_data.priority,
        alert_source=alert_data.alert_source
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    logger.info(
        "Alert created",
        extra={"alert_id": str(alert.alert_id), "customer_id": alert_data.customer_id}
    )
    
    return alert


async def list_alerts(
    db: Session,
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    customer_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    current_user_id: Optional[uuid.UUID] = None,
    current_user_role: Optional[str] = None
) -> List[Alert]:
    """
    List alerts with filters and role-based access control.
    - Analysts see only alerts assigned to them
    - Admins and super_admins see all alerts
    """
    query = db.query(Alert)
    
    # Role-based filtering
    if current_user_role == 'analyst' and current_user_id:
        # Analysts only see alerts assigned to them
        query = query.filter(Alert.assigned_to == str(current_user_id))
    
    # Additional filters
    if status:
        query = query.filter(Alert.status == status)
    if assigned_to:
        query = query.filter(Alert.assigned_to == assigned_to)
    if customer_id:
        query = query.filter(Alert.customer_id == customer_id)
    
    alerts = query.order_by(desc(Alert.created_at)).limit(limit).offset(offset).all()
    
    return alerts


async def get_alert(db: Session, alert_id: uuid.UUID) -> Optional[Alert]:
    """Get single alert"""
    return db.query(Alert).filter(Alert.alert_id == alert_id).first()


async def update_alert(db: Session, alert_id: uuid.UUID, update_data: AlertUpdate) -> Alert:
    """Update alert"""
    alert = await get_alert(db, alert_id)
    if not alert:
        raise ValueError(f"Alert not found: {alert_id}")
    
    if update_data.status:
        alert.status = update_data.status
        if update_data.status == "reviewing":
            alert.reviewed_at = datetime.utcnow()
        elif update_data.status == "closed":
            alert.closed_at = datetime.utcnow()
    
    if update_data.priority:
        alert.priority = update_data.priority
    
    if update_data.assigned_to:
        alert.assigned_to = update_data.assigned_to
        alert.assigned_at = datetime.utcnow()
    
    alert.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(alert)
    
    return alert


async def assign_alert(db: Session, alert_id: uuid.UUID, assigned_to: str) -> Alert:
    """Assign alert to user"""
    alert = await get_alert(db, alert_id)
    if not alert:
        raise ValueError(f"Alert not found: {alert_id}")
    
    alert.assigned_to = assigned_to
    alert.assigned_at = datetime.utcnow()
    alert.status = "assigned"
    alert.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(alert)
    
    logger.info(
        "Alert assigned",
        extra={"alert_id": str(alert_id), "assigned_to": assigned_to}
    )
    
    return alert


async def add_alert_note(db: Session, alert_id: uuid.UUID, note_text: str, created_by: str) -> AlertNote:
    """Add note to alert"""
    note = AlertNote(
        alert_id=alert_id,
        note_text=note_text,
        created_by=created_by
    )
    
    db.add(note)
    db.commit()
    db.refresh(note)
    
    return note


async def add_alert_tag(db: Session, alert_id: uuid.UUID, tag_name: str, tag_value: Optional[str], created_by: str) -> AlertTag:
    """Add tag to alert"""
    tag = AlertTag(
        alert_id=alert_id,
        tag_name=tag_name,
        tag_value=tag_value,
        created_by=created_by
    )
    
    db.add(tag)
    db.commit()
    db.refresh(tag)
    
    return tag


async def close_alert(db: Session, alert_id: uuid.UUID) -> Alert:
    """Close alert"""
    alert = await get_alert(db, alert_id)
    if not alert:
        raise ValueError(f"Alert not found: {alert_id}")
    
    alert.status = "closed"
    alert.closed_at = datetime.utcnow()
    alert.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(alert)
    
    return alert

