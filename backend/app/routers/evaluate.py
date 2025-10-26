"""Evaluate API endpoints"""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.schemas.rule import EvaluateRequest, EvaluateResponse
from app.services.rules import evaluate_rule_request
from app.core.errors import (
    RuleNotFoundError,
    RuleNotPublishedError,
    EvaluationError
)

router = APIRouter(tags=["evaluate"])


@router.post("/rules/{rule_id}/evaluate", response_model=EvaluateResponse)
async def evaluate_endpoint(
    rule_id: UUID,
    request: EvaluateRequest,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Evaluate a rule against provided context and features.
    
    Args:
        rule_id: Rule UUID
        request: Evaluation request with context and features
        
    Returns:
        Evaluation result with match, score, decision, and reasons
    """
    try:
        result = await evaluate_rule_request(
            db,
            rule_id,
            request.context,
            request.features,
            request.persist
        )
        return EvaluateResponse(**result)
    
    except RuleNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except RuleNotPublishedError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except EvaluationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Evaluation failed: {str(e)}"
        )

