"""
User registration service.
Handles fraud check and Keycloak user creation.
"""
from typing import Optional
from loguru import logger
import uuid

from app.schemas.user_registration import UserRegistrationRequest, UserRegistrationResponse
from app.schemas.decision_request import DecisionRequest
from app.adapters.orchestrator_client import OrchestratorClient
from app.adapters.keycloak_client import KeycloakClient
from app.adapters.backend_client import BackendClient
from app.core.exceptions import GatewayException


class UserRegistrationService:
    """Service for user registration with fraud detection."""
    
    # Configurable fraud score threshold
    FRAUD_SCORE_THRESHOLD = 0.7  # Reject if risk score > 0.7
    
    def __init__(
        self,
        orchestrator_client: Optional[OrchestratorClient] = None,
        keycloak_client: Optional[KeycloakClient] = None,
        backend_client: Optional[BackendClient] = None,
    ):
        """
        Initialize user registration service.
        
        Args:
            orchestrator_client: Orchestrator client instance
            keycloak_client: Keycloak client instance
            backend_client: Backend client instance
        """
        self.orchestrator = orchestrator_client or OrchestratorClient()
        self.keycloak = keycloak_client or KeycloakClient()
        self.backend = backend_client or BackendClient()
    
    async def register_user(
        self,
        registration_request: UserRegistrationRequest,
        ip_address: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> UserRegistrationResponse:
        """
        Register user with fraud detection check.
        
        Process:
        1. Perform fraud detection check on user data
        2. If fraud score is acceptable, create user in Keycloak
        3. If fraud score is high, reject registration
        
        Args:
            registration_request: User registration data
            ip_address: Client IP address
            request_id: Request correlation ID
            
        Returns:
            Registration response with status
        """
        # Step 1: Prepare fraud detection request
        transaction_id = f"reg_{uuid.uuid4().hex[:16]}"
        
        fraud_check_request = DecisionRequest(
            transaction_id=transaction_id,
            amount=0.0,  # No monetary transaction for registration
            currency="USD",
            merchant_id="user_registration",
            customer_id=registration_request.email,
            metadata={
                "type": "user_registration",
                "username": registration_request.username,
                "email": registration_request.email,
                "first_name": registration_request.first_name,
                "last_name": registration_request.last_name,
                "phone_number": registration_request.phone_number,
                "address": registration_request.address,
                "date_of_birth": registration_request.date_of_birth,
                "government_id": registration_request.government_id,
                "ip_address": ip_address or registration_request.ip_address,
                "device_fingerprint": registration_request.device_fingerprint,
                "tenant_id": registration_request.tenant_id,
            }
        )
        
        logger.info(
            "Starting user registration fraud check",
            extra={
                "username": registration_request.username,
                "email": registration_request.email,
                "transaction_id": transaction_id,
                "request_id": request_id,
            }
        )
        
        # Step 2: Call fraud detection orchestrator
        try:
            fraud_payload = {
                "transaction_id": fraud_check_request.transaction_id,
                "amount": fraud_check_request.amount,
                "currency": fraud_check_request.currency,
                "merchant_id": fraud_check_request.merchant_id,
                "customer_id": fraud_check_request.customer_id,
                "metadata": fraud_check_request.metadata,
                "timestamp": fraud_check_request.timestamp.isoformat(),
            }
            
            headers = {}
            if request_id:
                headers["X-Request-ID"] = request_id
            
            fraud_response = await self.orchestrator.post_decision(
                payload=fraud_payload,
                headers=headers,
            )
            
            risk_score = fraud_response.get("risk_score", 0.0)
            decision = fraud_response.get("decision", "pending")
            decision_id = fraud_response.get("decision_id")
            reasons = fraud_response.get("reasons", [])
            
            logger.info(
                "Fraud check completed",
                extra={
                    "transaction_id": transaction_id,
                    "decision": decision,
                    "risk_score": risk_score,
                    "decision_id": decision_id,
                }
            )
            
        except Exception as e:
            logger.error(f"Fraud check failed: {str(e)}")
            raise GatewayException(
                message="Fraud check failed",
                detail=str(e),
                status_code=500,
            )
        
        # Step 3: Evaluate fraud decision
        if decision == "declined" or risk_score > self.FRAUD_SCORE_THRESHOLD:
            logger.warning(
                "User registration rejected due to fraud risk",
                extra={
                    "username": registration_request.username,
                    "email": registration_request.email,
                    "risk_score": risk_score,
                    "decision": decision,
                    "reasons": reasons,
                }
            )
            
            return UserRegistrationResponse(
                status="rejected",
                message="Registration rejected: High fraud risk detected",
                username=registration_request.username,
                email=registration_request.email,
                tenant_id=registration_request.tenant_id,
                fraud_check_id=decision_id,
                fraud_risk_score=risk_score,
                rejection_reasons=reasons or ["High fraud risk score"],
            )
        
        # Step 4: Create user in Keycloak (fraud check passed)
        try:
            # Assign default role
            default_roles = ["analyst"]  # Default role for new users
            
            # Generate tenant_id if not provided
            tenant_id = registration_request.tenant_id or f"tenant-{uuid.uuid4().hex[:8]}"
            
            keycloak_user = await self.keycloak.create_user(
                username=registration_request.username,
                email=registration_request.email,
                first_name=registration_request.first_name,
                last_name=registration_request.last_name,
                password=registration_request.password,
                tenant_id=tenant_id,
                roles=default_roles,
                enabled=True,
            )
            
            logger.info(
                "User registration successful",
                extra={
                    "user_id": keycloak_user["user_id"],
                    "username": registration_request.username,
                    "email": registration_request.email,
                    "tenant_id": tenant_id,
                    "fraud_check_id": decision_id,
                    "risk_score": risk_score,
                }
            )
            
            # Step 5: Sync user to backend database
            try:
                await self.backend.sync_user({
                    "keycloak_id": keycloak_user["user_id"],
                    "username": registration_request.username,
                    "email": registration_request.email,
                    "first_name": registration_request.first_name,
                    "last_name": registration_request.last_name,
                    "role": default_roles[0],  # "analyst"
                    "tenant_id": tenant_id,
                    "enabled": True,
                })
                logger.info("User synced to backend database")
            except Exception as e:
                logger.error(f"Failed to sync user to backend: {str(e)}")
                # Don't fail registration if backend sync fails - user exists in Keycloak
            
            return UserRegistrationResponse(
                status="success",
                message="User registered successfully",
                user_id=keycloak_user["user_id"],
                username=registration_request.username,
                email=registration_request.email,
                tenant_id=tenant_id,
                fraud_check_id=decision_id,
                fraud_risk_score=risk_score,
            )
            
        except GatewayException as e:
            # User creation failed (e.g., user already exists)
            logger.error(f"User creation in Keycloak failed: {e.message}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during user creation: {str(e)}")
            raise GatewayException(
                message="User registration failed",
                detail=str(e),
                status_code=500,
            )
