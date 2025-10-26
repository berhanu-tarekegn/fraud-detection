"""Metrics and reporting API endpoints"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.models.alert import Alert
from app.models.case import Case
from app.models.disposition import Disposition
from app.models.index import RuleMatchIndex

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/summary")
async def get_metrics_summary(
    db: Session = Depends(get_db)
    #user: Dict[str, Any] = Depends(get_current_user)
):
    """Get dashboard summary metrics"""
    try:
        today = datetime.utcnow().date()
        
        # Alert metrics
        total_alerts = db.query(Alert).count()
        alerts_today = db.query(Alert).filter(
            func.date(Alert.created_at) == today
        ).count()
        open_alerts = db.query(Alert).filter(Alert.status == 'open').count()
        
        # Case metrics
        total_cases = db.query(Case).count()
        open_cases = db.query(Case).filter(Case.status.in_(['open', 'investigating'])).count()
        resolved_today = db.query(Case).filter(
            func.date(Case.resolved_at) == today
        ).count()
        
        # Disposition metrics
        total_dispositions = db.query(Disposition).count()
        true_positives = db.query(Disposition).filter(Disposition.disposition_type == 'true_positive').count()
        false_positives = db.query(Disposition).filter(Disposition.disposition_type == 'false_positive').count()
        
        fp_rate = (false_positives / total_dispositions * 100) if total_dispositions > 0 else 0
        
        # Total fraud amount
        total_fraud = db.query(func.sum(Disposition.fraud_amount)).scalar() or 0
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "alerts": {
                "total": total_alerts,
                "today": alerts_today,
                "open": open_alerts
            },
            "cases": {
                "total": total_cases,
                "open": open_cases,
                "resolved_today": resolved_today
            },
            "dispositions": {
                "total": total_dispositions,
                "true_positives": true_positives,
                "false_positives": false_positives,
                "false_positive_rate": round(fp_rate, 2)
            },
            "fraud_impact": {
                "total_fraud_amount": float(total_fraud)
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/alerts")
async def get_alert_metrics(
    days: int = Query(7, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get alert metrics"""
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        alerts = db.query(Alert).filter(Alert.created_at >= since).all()
        
        # Group by decision
        by_decision = {}
        for alert in alerts:
            by_decision[alert.decision] = by_decision.get(alert.decision, 0) + 1
        
        # Group by status
        by_status = {}
        for alert in alerts:
            by_status[alert.status] = by_status.get(alert.status, 0) + 1
        
        # Group by priority
        by_priority = {}
        for alert in alerts:
            by_priority[alert.priority] = by_priority.get(alert.priority, 0) + 1
        
        return {
            "period_days": days,
            "total_alerts": len(alerts),
            "by_decision": by_decision,
            "by_status": by_status,
            "by_priority": by_priority,
            "avg_score": sum([a.score for a in alerts]) / len(alerts) if alerts else 0
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/cases")
async def get_case_metrics(
    days: int = Query(7, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get case metrics"""
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        cases = db.query(Case).filter(Case.created_at >= since).all()
        
        # Group by status
        by_status = {}
        for case in cases:
            by_status[case.status] = by_status.get(case.status, 0) + 1
        
        # Group by disposition
        by_disposition = {}
        for case in cases:
            if case.disposition:
                by_disposition[case.disposition] = by_disposition.get(case.disposition, 0) + 1
        
        # Calculate avg resolution time for resolved cases
        resolved = [c for c in cases if c.resolved_at]
        if resolved:
            resolution_times = [
                (c.resolved_at - c.created_at).total_seconds() / 60
                for c in resolved
            ]
            avg_resolution_time = sum(resolution_times) / len(resolution_times)
        else:
            avg_resolution_time = 0
        
        return {
            "period_days": days,
            "total_cases": len(cases),
            "by_status": by_status,
            "by_disposition": by_disposition,
            "avg_resolution_time_minutes": round(avg_resolution_time, 2)
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/rules/{rule_id}/performance")
async def get_rule_performance(
    rule_id: UUID,
    days: int = Query(30, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get rule performance metrics"""
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get alerts generated by this rule
        alerts = db.query(Alert).filter(
            Alert.rule_id == rule_id,
            Alert.created_at >= since
        ).all()
        
        # Get cases from these alerts
        alert_ids = [a.alert_id for a in alerts]
        if alert_ids:
            cases = db.query(Case).filter(Case.alert_id.in_(alert_ids)).all()
            
            # Count dispositions
            case_ids = [c.case_id for c in cases]
            dispositions = db.query(Disposition).filter(Disposition.case_id.in_(case_ids)).all()
            
            true_positives = len([d for d in dispositions if d.disposition_type == 'true_positive'])
            false_positives = len([d for d in dispositions if d.disposition_type == 'false_positive'])
            
            precision = (true_positives / len(dispositions) * 100) if dispositions else 0
            
            fraud_prevented = sum([float(d.fraud_amount) for d in dispositions if d.fraud_amount and d.disposition_type == 'true_positive'])
        else:
            cases = []
            dispositions = []
            true_positives = 0
            false_positives = 0
            precision = 0
            fraud_prevented = 0
        
        return {
            "rule_id": str(rule_id),
            "period_days": days,
            "alerts_generated": len(alerts),
            "cases_created": len(cases),
            "dispositions": {
                "total": len(dispositions),
                "true_positives": true_positives,
                "false_positives": false_positives
            },
            "precision_rate": round(precision, 2),
            "fraud_prevented": fraud_prevented,
            "avg_score": sum([a.score for a in alerts]) / len(alerts) if alerts else 0
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/disposition-summary")
async def get_disposition_summary(
    days: int = Query(30, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get disposition summary metrics"""
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        dispositions = db.query(Disposition).filter(Disposition.resolved_at >= since).all()
        
        total = len(dispositions)
        true_positives = len([d for d in dispositions if d.disposition_type == 'true_positive'])
        false_positives = len([d for d in dispositions if d.disposition_type == 'false_positive'])
        unable_to_determine = len([d for d in dispositions if d.disposition_type == 'unable_to_determine'])
        
        precision = (true_positives / total * 100) if total > 0 else 0
        fp_rate = (false_positives / total * 100) if total > 0 else 0
        
        total_fraud = sum([float(d.fraud_amount) for d in dispositions if d.fraud_amount])
        
        return {
            "period_days": days,
            "total_dispositions": total,
            "breakdown": {
                "true_positive": true_positives,
                "false_positive": false_positives,
                "unable_to_determine": unable_to_determine
            },
            "rates": {
                "precision": round(precision, 2),
                "false_positive_rate": round(fp_rate, 2)
            },
            "total_fraud_amount": total_fraud
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/top-rules")
async def get_top_rules_by_alerts(
    days: int = Query(7, description="Number of days to analyze"),
    limit: int = Query(10, description="Number of top rules to return"),
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get top rules by alert volume"""
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        # Group alerts by rule
        results = db.query(
            Alert.rule_id,
            Alert.rule_name,
            func.count(Alert.alert_id).label('alert_count'),
            func.avg(Alert.score).label('avg_score')
        ).filter(
            Alert.created_at >= since
        ).group_by(Alert.rule_id, Alert.rule_name).order_by(desc('alert_count')).limit(limit).all()
        
        return {
            "period_days": days,
            "top_rules": [
                {
                    "rule_id": str(r.rule_id),
                    "rule_name": r.rule_name,
                    "alert_count": r.alert_count,
                    "avg_score": round(float(r.avg_score), 2) if r.avg_score else 0
                } for r in results
            ]
        }
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

