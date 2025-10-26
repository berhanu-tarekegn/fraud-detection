"""Investigation tools API endpoints"""
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.models.alert import Alert
from app.models.case import Case
from app.models.index import RuleMatchIndex

router = APIRouter(prefix="/investigation", tags=["investigation"])


@router.get("/customer/{customer_id}")
async def get_customer_360(
    customer_id: str,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get 360-degree view of customer"""
    try:
        # Get alerts
        alerts = db.query(Alert).filter(Alert.customer_id == customer_id).order_by(desc(Alert.created_at)).limit(50).all()
        
        # Get cases
        cases = db.query(Case).filter(Case.customer_id == customer_id).order_by(desc(Case.created_at)).limit(20).all()
        
        # Get rule matches
        matches = db.query(RuleMatchIndex).filter(RuleMatchIndex.customer_id == customer_id).order_by(desc(RuleMatchIndex.last_matched_at)).limit(100).all()
        
        # Aggregate stats
        total_alerts = len(alerts)
        open_cases = len([c for c in cases if c.status in ['open', 'investigating']])
        resolved_cases = len([c for c in cases if c.status == 'resolved'])
        
        true_positive_cases = len([c for c in cases if c.disposition == 'true_positive'])
        false_positive_cases = len([c for c in cases if c.disposition == 'false_positive'])
        
        total_fraud_amount = sum([float(c.fraud_amount) for c in cases if c.fraud_amount is not None]) if cases else 0
        
        # High-level stats
        high_risk_alerts = len([a for a in alerts if a.score >= 85])
        blocked_transactions = len([a for a in alerts if a.decision == 'block'])
        
        return {
            "customer_id": customer_id,
            "summary": {
                "total_alerts": total_alerts,
                "high_risk_alerts": high_risk_alerts,
                "blocked_transactions": blocked_transactions,
                "open_cases": open_cases,
                "resolved_cases": resolved_cases,
                "true_positives": true_positive_cases,
                "false_positives": false_positive_cases,
                "total_fraud_amount": total_fraud_amount
            },
            "recent_alerts": [
                {
                    "alert_id": str(a.alert_id),
                    "rule_name": a.rule_name,
                    "score": a.score,
                    "decision": a.decision,
                    "status": a.status,
                    "created_at": a.created_at.isoformat()
                } for a in alerts[:10]
            ],
            "cases": [
                {
                    "case_id": str(c.case_id),
                    "case_number": c.case_number,
                    "case_type": c.case_type,
                    "status": c.status,
                    "disposition": c.disposition,
                    "created_at": c.created_at.isoformat()
                } for c in cases
            ],
            "rule_matches": [
                {
                    "rule_id": str(m.rule_id),
                    "match_count": m.match_count,
                    "last_matched": m.last_matched_at.isoformat() if m.last_matched_at else None
                } for m in matches
            ]
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/customer/{customer_id}/timeline")
async def get_customer_timeline(
    customer_id: str,
    limit: int = 100,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get customer activity timeline"""
    try:
        # Combine alerts and cases into timeline
        alerts = db.query(Alert).filter(Alert.customer_id == customer_id).all()
        cases = db.query(Case).filter(Case.customer_id == customer_id).all()
        
        timeline = []
        
        # Add alerts to timeline
        for alert in alerts:
            timeline.append({
                "timestamp": alert.created_at.isoformat(),
                "event_type": "alert",
                "event_id": str(alert.alert_id),
                "description": f"Alert triggered: {alert.rule_name}",
                "score": alert.score,
                "decision": alert.decision,
                "status": alert.status
            })
        
        # Add cases to timeline
        for case in cases:
            timeline.append({
                "timestamp": case.created_at.isoformat(),
                "event_type": "case",
                "event_id": str(case.case_id),
                "description": f"Case created: {case.case_number}",
                "case_type": case.case_type,
                "status": case.status,
                "disposition": case.disposition
            })
        
        # Sort by timestamp
        timeline.sort(key=lambda x: x['timestamp'], reverse=True)
        
        return {
            "customer_id": customer_id,
            "total_events": len(timeline),
            "timeline": timeline[:limit]
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

