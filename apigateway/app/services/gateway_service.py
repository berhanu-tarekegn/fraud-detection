"""
Gateway service layer.
Business logic for processing requests and coordinating with adapters.
"""
from typing import Optional
from loguru import logger

from app.schemas.decision_request import DecisionRequest
from app.schemas.decision_response import DecisionResponse
from app.adapters.orchestrator_client import OrchestratorClient


class GatewayService:
    """Service for handling gateway business logic."""
    
    def __init__(self, orchestrator_client: Optional[OrchestratorClient] = None):
        """
        Initialize gateway service.
        
        Args:
            orchestrator_client: Optional orchestrator client instance
        """
        self.orchestrator = orchestrator_client or OrchestratorClient()
    
    async def create_decision(
        self,
        decision_request: DecisionRequest,
        tenant_id: Optional[str] = None,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> DecisionResponse:
        """
        Process decision request.
        
        Normalizes the request, forwards to orchestrator, and returns response.
        
        Args:
            decision_request: Decision request payload
            tenant_id: Tenant identifier from token
            user_id: User identifier from token
            request_id: Request correlation ID
            
        Returns:
            Decision response from orchestrator
        """
        # Prepare payload for orchestrator
        payload = {
            "transaction_id": decision_request.transaction_id,
            "amount": decision_request.amount,
            "currency": decision_request.currency,
            "merchant_id": decision_request.merchant_id,
            "customer_id": decision_request.customer_id,
            "metadata": decision_request.metadata or {},
            "timestamp": decision_request.timestamp.isoformat(),
        }
        
        # Add context information
        if tenant_id:
            payload["tenant_id"] = tenant_id
        if user_id:
            payload["user_id"] = user_id
        
        # Prepare headers
        headers = {}
        if request_id:
            headers["X-Request-ID"] = request_id
        
        logger.info(
            "Forwarding decision to orchestrator",
            extra={
                "transaction_id": decision_request.transaction_id,
                "tenant_id": tenant_id,
                "request_id": request_id,
            }
        )
        
        # Call orchestrator
        response_data = await self.orchestrator.post_decision(
            payload=payload,
            headers=headers,
        )
        
        # Parse and return response
        return DecisionResponse(**response_data)
