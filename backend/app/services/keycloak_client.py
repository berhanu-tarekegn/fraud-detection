"""Keycloak admin client for backend integration."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings
from app.core.errors import KeycloakIntegrationError

logger = logging.getLogger(__name__)


class KeycloakClient:
    """Async client that performs admin operations against Keycloak REST API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        realm: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        admin_username: Optional[str] = None,
        admin_password: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or settings.KEYCLOAK_URL).rstrip("/")
        self.realm = realm or settings.KEYCLOAK_REALM
        self.client_id = client_id or settings.KEYCLOAK_CLIENT_ID
        self.client_secret = client_secret or settings.KEYCLOAK_CLIENT_SECRET
        self.admin_username = admin_username or settings.KEYCLOAK_ADMIN_USERNAME
        self.admin_password = admin_password or settings.KEYCLOAK_ADMIN_PASSWORD
        self._admin_token: Optional[str] = None

    async def _get_admin_token(self) -> str:
        """Return admin token using client credentials or admin CLI fallback."""
        if self._admin_token:
            return self._admin_token

        token_url = f"{self.base_url}/realms/master/protocol/openid-connect/token"

        try:
            async with httpx.AsyncClient() as client:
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
                    raise KeycloakIntegrationError(
                        "No Keycloak admin credentials configured",
                        status_code=500,
                    )

            response.raise_for_status()
            data = response.json()
            self._admin_token = data["access_token"]
            logger.info("Obtained Keycloak admin token")
            return self._admin_token
        except httpx.HTTPStatusError as exc:
            logger.error("Keycloak admin token request failed: %s", exc.response.text)
            raise KeycloakIntegrationError(
                "Failed to authenticate with Keycloak",
                status_code=exc.response.status_code,
                detail=exc.response.text,
            ) from exc
        except Exception as exc:  # pragma: no cover - network errors
            logger.exception("Unexpected Keycloak admin auth failure")
            raise KeycloakIntegrationError("Failed to authenticate with Keycloak") from exc

    async def create_user(
        self,
        *,
        username: str,
        email: str,
        first_name: str,
        last_name: str,
        password: str,
        tenant_id: Optional[str] = None,
        roles: Optional[List[str]] = None,
        enabled: bool = True,
    ) -> Dict[str, Any]:
        """Create a new user and optionally assign roles."""
        admin_token = await self._get_admin_token()
        users_url = f"{self.base_url}/admin/realms/{self.realm}/users"

        user_data: Dict[str, Any] = {
            "username": username,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "enabled": enabled,
            "emailVerified": True,
            "credentials": [{"type": "password", "value": password, "temporary": False}],
        }

        attributes: Dict[str, List[str]] = {}
        if tenant_id:
            attributes["tenant_id"] = [tenant_id]
        if attributes:
            user_data["attributes"] = attributes

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    users_url,
                    json=user_data,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )

            if response.status_code == 409:
                raise KeycloakIntegrationError(
                    "User already exists",
                    status_code=409,
                    detail=response.text,
                )

            response.raise_for_status()
            location = response.headers.get("Location")
            user_id = location.split("/")[-1] if location else None

            if roles and user_id:
                await self._assign_roles(user_id, roles, admin_token)

            return {
                "user_id": user_id,
                "username": username,
                "email": email,
                "tenant_id": tenant_id,
                "roles": roles or [],
            }
        except KeycloakIntegrationError:
            raise
        except Exception as exc:  # pragma: no cover - network errors
            logger.exception("Unable to create Keycloak user")
            raise KeycloakIntegrationError("Failed to create user") from exc

    async def _assign_roles(self, user_id: str, roles: List[str], admin_token: str) -> None:
        """Assign realm roles."""
        roles_url = f"{self.base_url}/admin/realms/{self.realm}/roles"
        mapping_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"

        try:
            async with httpx.AsyncClient() as client:
                roles_resp = await client.get(
                    roles_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                roles_resp.raise_for_status()
                all_roles = roles_resp.json()

                roles_to_assign = [role for role in all_roles if role["name"] in roles]
                if not roles_to_assign:
                    return

                assign_resp = await client.post(
                    mapping_url,
                    json=roles_to_assign,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                assign_resp.raise_for_status()
        except Exception as exc:  # pragma: no cover
            logger.warning("Failed to assign roles for user %s: %s", user_id, exc)

    async def _remove_roles(self, user_id: str, roles: List[str], admin_token: str) -> None:
        """Remove realm roles from a user."""
        roles_url = f"{self.base_url}/admin/realms/{self.realm}/roles"
        mapping_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"

        try:
            async with httpx.AsyncClient() as client:
                roles_resp = await client.get(
                    roles_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                roles_resp.raise_for_status()
                all_roles = roles_resp.json()

                roles_to_remove = [role for role in all_roles if role["name"] in roles]
                if not roles_to_remove:
                    return

                delete_resp = await client.delete(
                    mapping_url,
                    json=roles_to_remove,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                delete_resp.raise_for_status()
        except Exception as exc:  # pragma: no cover
            logger.warning("Failed to remove roles for user %s: %s", user_id, exc)

    async def _get_user_roles(self, user_id: str, admin_token: str) -> List[str]:
        """Return realm roles for a user."""
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
                response.raise_for_status()
                return [role["name"] for role in response.json()]
        except Exception as exc:  # pragma: no cover
            logger.warning("Failed to fetch Keycloak roles for user %s: %s", user_id, exc)
            return []

    async def get_users(self, *, max_results: int = 100, first: int = 0) -> List[Dict[str, Any]]:
        """Return a paginated list of users."""
        admin_token = await self._get_admin_token()
        url = f"{self.base_url}/admin/realms/{self.realm}/users"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    params={"max": max_results, "first": first},
                    timeout=10.0,
                )
                response.raise_for_status()
                users = response.json()

            for user in users:
                user["roles"] = await self._get_user_roles(user["id"], admin_token)

            return users
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch Keycloak users")
            raise KeycloakIntegrationError("Failed to retrieve users") from exc

    async def get_users_by_role(self, *, role_name: str) -> List[Dict[str, Any]]:
        """Return all users that have the specified role."""
        all_users = await self.get_users(max_results=200, first=0)
        return [user for user in all_users if role_name in user.get("roles", [])]

    async def get_user(self, user_id: str) -> Dict[str, Any]:
        """Return details for a single Keycloak user."""
        admin_token = await self._get_admin_token()
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )

            if response.status_code == 404:
                raise KeycloakIntegrationError("User not found", status_code=404)

            response.raise_for_status()
            data = response.json()
            data["roles"] = await self._get_user_roles(user_id, admin_token)
            return data
        except KeycloakIntegrationError:
            raise
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch Keycloak user %s", user_id)
            raise KeycloakIntegrationError("Failed to retrieve user") from exc

    async def update_user(self, user_id: str, **kwargs: Any) -> Dict[str, Any]:
        """Update user attributes and/or roles."""
        admin_token = await self._get_admin_token()
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"
        roles = kwargs.pop("roles", None)

        try:
            async with httpx.AsyncClient() as client:
                if kwargs:
                    response = await client.put(
                        url,
                        json=kwargs,
                        headers={"Authorization": f"Bearer {admin_token}"},
                        timeout=10.0,
                    )
                    if response.status_code == 404:
                        raise KeycloakIntegrationError("User not found", status_code=404)
                    response.raise_for_status()

            if roles is not None:
                existing_roles = await self._get_user_roles(user_id, admin_token)
                if existing_roles:
                    await self._remove_roles(user_id, existing_roles, admin_token)
                if roles:
                    await self._assign_roles(user_id, roles, admin_token)

            return await self.get_user(user_id)
        except KeycloakIntegrationError:
            raise
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to update Keycloak user %s", user_id)
            raise KeycloakIntegrationError("Failed to update user") from exc

    async def delete_user(self, user_id: str) -> None:
        """Delete a Keycloak user."""
        admin_token = await self._get_admin_token()
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            if response.status_code == 404:
                raise KeycloakIntegrationError("User not found", status_code=404)
            response.raise_for_status()
        except KeycloakIntegrationError:
            raise
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to delete Keycloak user %s", user_id)
            raise KeycloakIntegrationError("Failed to delete user") from exc
