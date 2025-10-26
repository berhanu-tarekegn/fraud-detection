"""
Analyst registration service for admin use.
Handles Keycloak user creation and backend sync without fraud checks.
"""
from typing import Optional
from loguru import logger
import uuid

from app.schemas.user_registration import AnalystRegistrationRequest, UserRegistrationResponse
from app.adapters.keycloak_client import KeycloakClient
from app.adapters.backend_client import BackendClient
from app.core.exceptions import GatewayException


class AnalystRegistrationService:
    """Service for analyst registration by admins."""
    
    def __init__(
        self,
        keycloak_client: Optional[KeycloakClient] = None,
        backend_client: Optional[BackendClient] = None,
    ):
        """
        Initialize analyst registration service.
        
        Args:
            keycloak_client: Keycloak client instance
            backend_client: Backend API client instance
        """
        self.keycloak = keycloak_client or KeycloakClient()
        self.backend = backend_client or BackendClient()
    
    async def register_analyst(
        self,
        registration_request: AnalystRegistrationRequest,
        tenant_id: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> UserRegistrationResponse:
        """
        Register analyst user (admin operation).
        
        Process:
        1. Create user in Keycloak with assigned role
        2. Sync user to backend database
        3. Return registration status
        
        Args:
            registration_request: Analyst registration data
            tenant_id: Tenant ID from admin's token
            request_id: Request correlation ID
            
        Returns:
            Registration response with status
        """
        logger.info(
            "Starting analyst registration",
            extra={
                "username": registration_request.username,
                "email": registration_request.email,
                "role": registration_request.role,
                "request_id": request_id,
            }
        )
        
        # Step 1: Create user in Keycloak
        try:
            # Generate tenant_id if not provided
            final_tenant_id = tenant_id or f"tenant-{uuid.uuid4().hex[:8]}"
            
            keycloak_user = await self.keycloak.create_user(
                username=registration_request.username,
                email=registration_request.email,
                first_name=registration_request.first_name,
                last_name=registration_request.last_name,
                password=registration_request.password,
                tenant_id=final_tenant_id,
                roles=[registration_request.role],
                enabled=True,
            )
            
            logger.info(
                "User created in Keycloak",
                extra={
                    "keycloak_user_id": keycloak_user["user_id"],
                    "username": registration_request.username,
                    "email": registration_request.email,
                }
            )
            
        except GatewayException as e:
            # User creation failed (e.g., user already exists)
            logger.error(f"Keycloak user creation failed: {e.message}")
            return UserRegistrationResponse(
                status="error",
                message=e.message,
                email=registration_request.email,
                username=registration_request.username,
            )
        except Exception as e:
            logger.error(f"Unexpected error during Keycloak user creation: {str(e)}")
            raise GatewayException(
                message="User registration failed",
                detail=str(e),
                status_code=500,
            )
        
        # Step 2: Sync user to backend database
        try:
            backend_user = await self.backend.sync_user({
                "keycloak_id": keycloak_user["user_id"],
                "username": registration_request.username,
                "email": registration_request.email,
                "first_name": registration_request.first_name,
                "last_name": registration_request.last_name,
                "role": registration_request.role,
                "tenant_id": final_tenant_id,
                "enabled": True,
            })
            
            logger.info(
                "Analyst registration successful",
                extra={
                    "keycloak_user_id": keycloak_user["user_id"],
                    "backend_user_id": backend_user.get("user_id"),
                    "username": registration_request.username,
                    "email": registration_request.email,
                    "role": registration_request.role,
                }
            )
            
            return UserRegistrationResponse(
                status="success",
                message="Analyst registered successfully",
                user_id=keycloak_user["user_id"],
                username=registration_request.username,
                email=registration_request.email,
                tenant_id=final_tenant_id,
            )
            
        except Exception as e:
            # Backend sync failed, but user exists in Keycloak
            logger.error(f"Backend sync failed (user exists in Keycloak): {str(e)}")
            
            # Return partial success
            return UserRegistrationResponse(
                status="warning",
                message="User created in Keycloak but backend sync failed. Contact administrator.",
                user_id=keycloak_user["user_id"],
                username=registration_request.username,
                email=registration_request.email,
                tenant_id=final_tenant_id,
            )
