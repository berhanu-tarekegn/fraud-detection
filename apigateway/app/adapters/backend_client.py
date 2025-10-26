"""
Backend API client adapter.
Handles communication with the fraud detection backend service.
"""
import httpx
from typing import Any, Dict, Optional
from loguru import logger
import asyncio

from app.config import settings
from app.core.exceptions import GatewayException


class BackendClient:
    """HTTP client for backend API with retry logic."""
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
        api_key: Optional[str] = None,
    ):
        """
        Initialize backend client.
        
        Args:
            base_url: Backend base URL (defaults to orchestrator URL)
            timeout: Request timeout in seconds
            api_key: API key for backend authentication
        """
        self.base_url = (base_url or settings.orchestrator_url).rstrip("/")
        self.timeout = timeout or 10.0
        self.api_key = api_key or getattr(settings, 'backend_api_key', settings.orchestrator_url)
    
    async def sync_user(
        self,
        user_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Sync user to backend database.
        
        Args:
            user_data: User information from Keycloak
                - keycloak_id: Keycloak user ID
                - username: Username
                - email: Email address
                - first_name: First name
                - last_name: Last name
                - role: User role (analyst, admin, etc.)
                - tenant_id: Tenant identifier
                - enabled: Whether user is active
            
        Returns:
            Created/updated user data from backend
            
        Raises:
            GatewayException: If sync fails
        """
        url = f"{self.base_url}/api/users/sync"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    url,
                    json=user_data,
                    headers={"x-api-key": self.api_key}
                )
                response.raise_for_status()
                
                result = response.json()
                
                logger.info(
                    "User synced to backend successfully",
                    extra={
                        "keycloak_id": user_data.get("keycloak_id"),
                        "email": user_data.get("email"),
                        "backend_user_id": result.get("user_id")
                    }
                )
                
                return result
                
        except httpx.HTTPStatusError as e:
            logger.error(
                f"Backend user sync failed with status {e.response.status_code}",
                extra={
                    "status_code": e.response.status_code,
                    "response": e.response.text,
                    "user_email": user_data.get("email")
                }
            )
            raise GatewayException(
                message="Failed to sync user to backend",
                detail=f"Status {e.response.status_code}: {e.response.text}",
                status_code=502
            )
            
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            logger.error(f"Backend connection error: {str(e)}")
            raise GatewayException(
                message="Backend service unavailable",
                detail=str(e),
                status_code=503
            )
            
        except Exception as e:
            logger.error(f"Unexpected error during backend sync: {str(e)}")
            raise GatewayException(
                message="Backend sync failed",
                detail=str(e),
                status_code=500
            )
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Check backend health.
        
        Returns:
            Health status response
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/health")
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.warning(f"Backend health check failed: {str(e)}")
            return {"status": "unhealthy", "error": str(e)}
