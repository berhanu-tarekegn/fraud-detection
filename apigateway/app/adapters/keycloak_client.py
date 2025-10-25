"""
Keycloak client adapter.
Handles communication with Keycloak for user management.
"""
import httpx
from typing import Any, Dict, Optional
from loguru import logger

from app.config import settings
from app.core.exceptions import GatewayException


class KeycloakClient:
    """HTTP client for Keycloak admin operations."""
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        realm: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        """
        Initialize Keycloak client.
        
        Args:
            base_url: Keycloak base URL
            realm: Keycloak realm name
            client_id: Client ID
            client_secret: Client secret for admin access
        """
        self.base_url = (base_url or settings.keycloak_url).rstrip("/")
        self.realm = realm or settings.keycloak_realm
        self.client_id = client_id or settings.keycloak_client_id
        self.client_secret = client_secret or settings.keycloak_client_secret
        self._admin_token: Optional[str] = None
    
    async def _get_admin_token(self) -> str:
        """
        Get admin access token for Keycloak API calls.
        Uses service account credentials.
        
        Returns:
            Admin access token
        """
        if self._admin_token:
            return self._admin_token
        
        token_url = f"{self.base_url}/realms/{self.realm}/protocol/openid-connect/token"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                    },
                    timeout=10.0,
                )
                response.raise_for_status()
                data = response.json()
                self._admin_token = data["access_token"]
                return self._admin_token
                
        except Exception as e:
            logger.error(f"Failed to get Keycloak admin token: {str(e)}")
            raise GatewayException(
                message="Failed to authenticate with Keycloak",
                detail=str(e),
                status_code=500,
            )
    
    async def create_user(
        self,
        username: str,
        email: str,
        first_name: str,
        last_name: str,
        password: str,
        tenant_id: Optional[str] = None,
        roles: Optional[list[str]] = None,
        enabled: bool = True,
    ) -> Dict[str, Any]:
        """
        Create a new user in Keycloak.
        
        Args:
            username: Username
            email: Email address
            first_name: First name
            last_name: Last name
            password: User password
            tenant_id: Tenant identifier
            roles: List of realm roles to assign
            enabled: Whether user is enabled
            
        Returns:
            Created user information
        """
        admin_token = await self._get_admin_token()
        users_url = f"{self.base_url}/admin/realms/{self.realm}/users"
        
        # Prepare user data
        user_data = {
            "username": username,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "enabled": enabled,
            "emailVerified": True,
            "credentials": [
                {
                    "type": "password",
                    "value": password,
                    "temporary": False,
                }
            ],
        }
        
        # Add custom attributes
        attributes = {}
        if tenant_id:
            attributes["tenant_id"] = [tenant_id]
        
        if attributes:
            user_data["attributes"] = attributes
        
        try:
            # Create user
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    users_url,
                    json=user_data,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                
                if response.status_code == 409:
                    raise GatewayException(
                        message="User already exists",
                        detail=f"User with username '{username}' or email '{email}' already exists",
                        status_code=409,
                    )
                
                response.raise_for_status()
                
                # Get user ID from Location header
                location = response.headers.get("Location")
                user_id = location.split("/")[-1] if location else None
                
                # Assign roles if provided
                if roles and user_id:
                    await self._assign_roles(user_id, roles, admin_token)
                
                logger.info(
                    "User created in Keycloak",
                    extra={
                        "username": username,
                        "email": email,
                        "user_id": user_id,
                        "tenant_id": tenant_id,
                    }
                )
                
                return {
                    "user_id": user_id,
                    "username": username,
                    "email": email,
                    "tenant_id": tenant_id,
                    "roles": roles or [],
                }
                
        except GatewayException:
            raise
        except Exception as e:
            logger.error(f"Failed to create user in Keycloak: {str(e)}")
            raise GatewayException(
                message="Failed to create user",
                detail=str(e),
                status_code=500,
            )
    
    async def _assign_roles(
        self,
        user_id: str,
        roles: list[str],
        admin_token: str,
    ) -> None:
        """
        Assign realm roles to a user.
        
        Args:
            user_id: User ID
            roles: List of role names
            admin_token: Admin access token
        """
        # Get available realm roles
        roles_url = f"{self.base_url}/admin/realms/{self.realm}/roles"
        user_roles_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"
        
        try:
            async with httpx.AsyncClient() as client:
                # Get all realm roles
                response = await client.get(
                    roles_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                response.raise_for_status()
                all_roles = response.json()
                
                # Filter roles to assign
                roles_to_assign = [
                    role for role in all_roles
                    if role["name"] in roles
                ]
                
                if roles_to_assign:
                    # Assign roles
                    response = await client.post(
                        user_roles_url,
                        json=roles_to_assign,
                        headers={"Authorization": f"Bearer {admin_token}"},
                        timeout=10.0,
                    )
                    response.raise_for_status()
                    
                    logger.info(
                        "Roles assigned to user",
                        extra={
                            "user_id": user_id,
                            "roles": roles,
                        }
                    )
                    
        except Exception as e:
            logger.warning(f"Failed to assign roles: {str(e)}")
            # Don't fail user creation if role assignment fails
