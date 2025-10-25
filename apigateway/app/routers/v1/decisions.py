"""
Decision endpoint for fraud detection.
Forwards requests to the orchestrator service.
"""
from fastapi import APIRouter, Request, Depends
from loguru import logger

from app.schemas.decision_request import DecisionRequest
from app.schemas.decision_response import DecisionResponse
from app.services.gateway_service import GatewayService

router = APIRouter(prefix="/v1", tags=["Decisions"])


def get_gateway_service() -> GatewayService:
    """Dependency to get gateway service instance."""
    return GatewayService()


@router.post(
    "/decisions",
    response_model=DecisionResponse,
    summary="Create fraud decision",
    description="Submit transaction for fraud detection and get decision from orchestrator"
)
async def create_decision(
    request: Request,
    decision_request: DecisionRequest,
    gateway_service: GatewayService = Depends(get_gateway_service)
) -> DecisionResponse:
    """
    Create fraud decision for transaction.
    
    Forwards the request to the fraud intelligence orchestrator
    and returns the decision response.
    
    Args:
        request: FastAPI request object (contains user context)
        decision_request: Decision request payload
        gateway_service: Gateway service instance
        
    Returns:
        Decision response from orchestrator
    """
    # Get user context
    user_info = request.state.user
    tenant_id = request.state.tenant_id
    request_id = request.state.request_id
    
    logger.info(
        "Processing decision request",
        extra={
            "transaction_id": decision_request.transaction_id,
            "tenant_id": tenant_id,
            "user_id": user_info.get("sub"),
            "request_id": request_id,
        }
    )
    
    # Forward to orchestrator
    response = await gateway_service.create_decision(
        decision_request=decision_request,
        tenant_id=tenant_id,
        user_id=user_info.get("sub"),
        request_id=request_id,
    )
    
    logger.info(
        "Decision completed",
        extra={
            "transaction_id": decision_request.transaction_id,
            "decision": response.decision,
            "decision_id": response.decision_id,
            "request_id": request_id,
        }
    )
    
    return response
