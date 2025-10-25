"""
User registration endpoint.
Handles user registration with fraud detection check before Keycloak registration.
"""
from fastapi import APIRouter, Request, Depends, status
from loguru import logger

from app.schemas.user_registration import UserRegistrationRequest, UserRegistrationResponse
from app.services.user_registration_service import UserRegistrationService

router = APIRouter(prefix="/v1", tags=["User Registration"])


def get_registration_service() -> UserRegistrationService:
    """Dependency to get user registration service instance."""
    return UserRegistrationService()


@router.post(
    "/register",
    response_model=UserRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user with fraud check",
    description="""
    Register a new user with fraud detection validation.
    
    Process:
    1. Validates user data and performs fraud detection check
    2. If fraud risk is acceptable, creates user in Keycloak
    3. If fraud risk is high, rejects registration
    
    This is a public endpoint (no authentication required).
    """
)
async def register_user(
    request: Request,
    registration_request: UserRegistrationRequest,
    registration_service: UserRegistrationService = Depends(get_registration_service)
) -> UserRegistrationResponse:
    """
    Register new user with fraud detection.
    
    Args:
        request: FastAPI request object
        registration_request: User registration data
        registration_service: Registration service instance
        
    Returns:
        Registration response with status
    """
    # Get client IP address
    ip_address = None
    if request.client:
        ip_address = request.client.host
    
    # Get request ID if available
    request_id = getattr(request.state, "request_id", None)
    
    logger.info(
        "User registration request received",
        extra={
            "username": registration_request.username,
            "email": registration_request.email,
            "ip_address": ip_address,
            "request_id": request_id,
        }
    )
    
    # Process registration
    response = await registration_service.register_user(
        registration_request=registration_request,
        ip_address=ip_address,
        request_id=request_id,
    )
    
    # Log result
    if response.status == "success":
        logger.info(
            "User registration successful",
            extra={
                "user_id": response.user_id,
                "username": response.username,
                "email": response.email,
                "fraud_risk_score": response.fraud_risk_score,
            }
        )
    else:
        logger.warning(
            "User registration rejected",
            extra={
                "username": response.username,
                "email": response.email,
                "fraud_risk_score": response.fraud_risk_score,
                "rejection_reasons": response.rejection_reasons,
            }
        )
    
    return response
