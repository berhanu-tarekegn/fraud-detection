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
        admin_username: Optional[str] = None,
        admin_password: Optional[str] = None,
    ):
        """
        Initialize Keycloak client.
        
        Args:
            base_url: Keycloak base URL
            realm: Keycloak realm name
            client_id: Client ID
            client_secret: Client secret for admin access
            admin_username: Admin username for fallback authentication
            admin_password: Admin password for fallback authentication
        """
        self.base_url = (base_url or settings.keycloak_url).rstrip("/")
        self.realm = realm or settings.keycloak_realm
        self.client_id = client_id or settings.keycloak_client_id
        self.client_secret = client_secret or settings.keycloak_client_secret
        self.admin_username = admin_username or settings.keycloak_admin_username
        self.admin_password = admin_password or settings.keycloak_admin_password
        self._admin_token: Optional[str] = None
    
    async def _get_admin_token(self) -> str:
        """
        Get admin access token for Keycloak API calls.
        Uses client credentials if available, otherwise falls back to admin username/password.
        
        Returns:
            Admin access token
        """
        if self._admin_token:
            return self._admin_token
        
        # Use master realm for admin authentication
        token_url = f"{self.base_url}/realms/master/protocol/openid-connect/token"
        
        try:
            async with httpx.AsyncClient() as client:
                # Try client credentials first if client_secret is available
                if self.client_secret:
                    response = await client.post(
                        token_url,
                        data={
                            "grant_type": "client_credentials",
                            "client_id": self.client_id,
                            "client_secret": self.client_secret,
                        },
                        timeout=10.0,
                    )
                # Fallback to admin username/password
                elif self.admin_username and self.admin_password:
                    response = await client.post(
                        token_url,
                        data={
                            "grant_type": "password",
                            "client_id": "admin-cli",
                            "username": self.admin_username,
                            "password": self.admin_password,
                        },
                        timeout=10.0,
                    )
                else:
                    raise GatewayException(
                        message="No Keycloak admin credentials configured",
                        detail="Either client_secret or admin credentials must be provided",
                        status_code=500,
                    )
                
                response.raise_for_status()
                data = response.json()
                self._admin_token = data["access_token"]
                logger.info("Keycloak admin token acquired successfully")
                return self._admin_token
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to get Keycloak admin token: HTTP {e.response.status_code} - {e.response.text}")
            raise GatewayException(
                message="Failed to authenticate with Keycloak",
                detail=f"HTTP {e.response.status_code}: {e.response.text}",
                status_code=500,
            )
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
    
    async def get_users(
        self,
        max_results: int = 100,
        first: int = 0,
    ) -> list[Dict[str, Any]]:
        """
        Get all users from Keycloak.
        
        Args:
            max_results: Maximum number of results to return
            first: Index of first result
            
        Returns:
            List of user dictionaries
        """
        admin_token = await self._get_admin_token()
        users_url = f"{self.base_url}/admin/realms/{self.realm}/users"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    users_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    params={"max": max_results, "first": first},
                    timeout=10.0,
                )
                response.raise_for_status()
                users = response.json()
                
                # Enrich with roles
                for user in users:
                    user_roles = await self._get_user_roles(user["id"], admin_token)
                    user["roles"] = user_roles
                
                return users
                
        except Exception as e:
            logger.error(f"Failed to get users from Keycloak: {str(e)}")
            raise GatewayException(
                message="Failed to retrieve users",
                detail=str(e),
                status_code=500,
            )
    
    async def get_users_by_role(
        self,
        role_name: str,
    ) -> list[Dict[str, Any]]:
        """
        Get users with a specific role.
        
        Args:
            role_name: Name of the role
            
        Returns:
            List of users with the role
        """
        admin_token = await self._get_admin_token()
        role_users_url = f"{self.base_url}/admin/realms/{self.realm}/roles/{role_name}/users"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    role_users_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                
                if response.status_code == 404:
                    raise GatewayException(
                        message=f"Role '{role_name}' not found",
                        detail=f"The role '{role_name}' does not exist in realm '{self.realm}'",
                        status_code=404,
                    )
                
                response.raise_for_status()
                users = response.json()
                
                # Enrich with full role information
                for user in users:
                    user_roles = await self._get_user_roles(user["id"], admin_token)
                    user["roles"] = user_roles
                
                return users
                
        except GatewayException:
            raise
        except Exception as e:
            logger.error(f"Failed to get users by role from Keycloak: {str(e)}")
            raise GatewayException(
                message="Failed to retrieve users by role",
                detail=str(e),
                status_code=500,
            )
    
    async def _get_user_roles(
        self,
        user_id: str,
        admin_token: str,
    ) -> list[str]:
        """
        Get all roles for a user.
        
        Args:
            user_id: User ID
            admin_token: Admin access token
            
        Returns:
            List of role names
        """
        user_roles_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    user_roles_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                response.raise_for_status()
                roles_data = response.json()
                
                return [role["name"] for role in roles_data]
                
        except Exception as e:
            logger.warning(f"Failed to get user roles: {str(e)}")
            return []
    
    async def get_user(
        self,
        user_id: str,
    ) -> Dict[str, Any]:
        """
        Get a specific user by ID.
        
        Args:
            user_id: Keycloak user ID
            
        Returns:
            User dictionary
        """
        admin_token = await self._get_admin_token()
        user_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    user_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                
                if response.status_code == 404:
                    raise GatewayException(
                        message="User not found",
                        detail=f"User with ID '{user_id}' not found",
                        status_code=404,
                    )
                
                response.raise_for_status()
                user = response.json()
                
                # Add roles
                user["roles"] = await self._get_user_roles(user_id, admin_token)
                
                return user
                
        except GatewayException:
            raise
        except Exception as e:
            logger.error(f"Failed to get user from Keycloak: {str(e)}")
            raise GatewayException(
                message="Failed to retrieve user",
                detail=str(e),
                status_code=500,
            )
    
    async def update_user(
        self,
        user_id: str,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Update a user in Keycloak.
        
        Args:
            user_id: Keycloak user ID
            **kwargs: User attributes to update (email, firstName, lastName, enabled, etc.)
            
        Returns:
            Updated user information
        """
        admin_token = await self._get_admin_token()
        user_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"
        
        # Extract roles if provided
        roles = kwargs.pop("roles", None)
        
        try:
            async with httpx.AsyncClient() as client:
                # Update user attributes
                if kwargs:
                    response = await client.put(
                        user_url,
                        json=kwargs,
                        headers={"Authorization": f"Bearer {admin_token}"},
                        timeout=10.0,
                    )
                    
                    if response.status_code == 404:
                        raise GatewayException(
                            message="User not found",
                            detail=f"User with ID '{user_id}' not found",
                            status_code=404,
                        )
                    
                    response.raise_for_status()
                
                # Update roles if provided
                if roles is not None:
                    # First, remove all existing realm roles
                    existing_roles = await self._get_user_roles(user_id, admin_token)
                    if existing_roles:
                        await self._remove_roles(user_id, existing_roles, admin_token)
                    
                    # Then assign new roles
                    if roles:
                        await self._assign_roles(user_id, roles, admin_token)
                
                logger.info(
                    "User updated in Keycloak",
                    extra={
                        "user_id": user_id,
                    }
                )
                
                # Return updated user
                return await self.get_user(user_id)
                
        except GatewayException:
            raise
        except Exception as e:
            logger.error(f"Failed to update user in Keycloak: {str(e)}")
            raise GatewayException(
                message="Failed to update user",
                detail=str(e),
                status_code=500,
            )
    
    async def _remove_roles(
        self,
        user_id: str,
        roles: list[str],
        admin_token: str,
    ) -> None:
        """
        Remove realm roles from a user.
        
        Args:
            user_id: User ID
            roles: List of role names to remove
            admin_token: Admin access token
        """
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
                
                # Filter roles to remove
                roles_to_remove = [
                    role for role in all_roles
                    if role["name"] in roles
                ]
                
                if roles_to_remove:
                    # Remove roles
                    response = await client.delete(
                        user_roles_url,
                        json=roles_to_remove,
                        headers={"Authorization": f"Bearer {admin_token}"},
                        timeout=10.0,
                    )
                    response.raise_for_status()
                    
        except Exception as e:
            logger.warning(f"Failed to remove roles: {str(e)}")
    
    async def delete_user(
        self,
        user_id: str,
    ) -> None:
        """
        Delete a user from Keycloak.
        
        Args:
            user_id: Keycloak user ID
        """
        admin_token = await self._get_admin_token()
        user_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    user_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                
                if response.status_code == 404:
                    raise GatewayException(
                        message="User not found",
                        detail=f"User with ID '{user_id}' not found",
                        status_code=404,
                    )
                
                response.raise_for_status()
                
                logger.info(
                    "User deleted from Keycloak",
                    extra={
                        "user_id": user_id,
                    }
                )
                
        except GatewayException:
            raise
        except Exception as e:
            logger.error(f"Failed to delete user from Keycloak: {str(e)}")
            raise GatewayException(
                message="Failed to delete user",
                detail=str(e),
                status_code=500,
            )
            # Don't fail user creation if role assignment fails
