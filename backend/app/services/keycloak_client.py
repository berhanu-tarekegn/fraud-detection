"""Async Keycloak admin client."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings
from app.core.errors import KeycloakIntegrationError

logger = logging.getLogger(__name__)


class KeycloakClient:
    """Thin wrapper around the Keycloak admin REST API."""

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
        if self._admin_token:
            return self._admin_token

        token_url = f"{self.base_url}/realms/master/protocol/openid-connect/token"

        try:
            async with httpx.AsyncClient() as client:
                if self.client_secret:
                    resp = await client.post(
                        token_url,
                        data={
                            "grant_type": "client_credentials",
                            "client_id": self.client_id,
                            "client_secret": self.client_secret,
                        },
                        timeout=10.0,
                    )
                elif self.admin_username and self.admin_password:
                    resp = await client.post(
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

            resp.raise_for_status()
            payload = resp.json()
            self._admin_token = payload["access_token"]
            return self._admin_token

        except httpx.HTTPStatusError as exc:  # pragma: no cover - network failure
            logger.error("Keycloak admin auth failed: %s", exc.response.text)
            raise KeycloakIntegrationError(
                "Failed to authenticate with Keycloak",
                status_code=exc.response.status_code,
                detail=exc.response.text,
            ) from exc
        except Exception as exc:  # pragma: no cover
            logger.exception("Unexpected Keycloak auth failure")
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
        admin_token = await self._get_admin_token()
        users_url = f"{self.base_url}/admin/realms/{self.realm}/users"

        user_payload: Dict[str, Any] = {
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
            user_payload["attributes"] = attributes

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    users_url,
                    json=user_payload,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )

            if resp.status_code == 409:
                raise KeycloakIntegrationError("User already exists", status_code=409, detail=resp.text)

            resp.raise_for_status()
            location = resp.headers.get("Location")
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
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to create user in Keycloak")
            raise KeycloakIntegrationError("Failed to create user") from exc

    async def get_users(self, *, max_results: int = 100, first: int = 0) -> List[Dict[str, Any]]:
        admin_token = await self._get_admin_token()
        users_url = f"{self.base_url}/admin/realms/{self.realm}/users"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    users_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    params={"max": max_results, "first": first},
                    timeout=10.0,
                )
            resp.raise_for_status()
            users = resp.json()
            for user in users:
                user["roles"] = await self._get_user_roles(user["id"], admin_token)
            return users
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch Keycloak users")
            raise KeycloakIntegrationError("Failed to retrieve users") from exc

    async def get_users_by_role(self, *, role_name: str) -> List[Dict[str, Any]]:
        users = await self.get_users(max_results=200, first=0)
        return [user for user in users if role_name in user.get("roles", [])]

    async def get_user(self, user_id: str) -> Dict[str, Any]:
        admin_token = await self._get_admin_token()
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            if resp.status_code == 404:
                raise KeycloakIntegrationError("User not found", status_code=404)
            resp.raise_for_status()
            data = resp.json()
            data["roles"] = await self._get_user_roles(user_id, admin_token)
            return data
        except KeycloakIntegrationError:
            raise
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch Keycloak user")
            raise KeycloakIntegrationError("Failed to retrieve user") from exc

    async def update_user(self, user_id: str, **kwargs: Any) -> Dict[str, Any]:
        admin_token = await self._get_admin_token()
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"
        roles = kwargs.pop("roles", None)
        try:
            async with httpx.AsyncClient() as client:
                if kwargs:
                    resp = await client.put(
                        url,
                        json=kwargs,
                        headers={"Authorization": f"Bearer {admin_token}"},
                        timeout=10.0,
                    )
                    if resp.status_code == 404:
                        raise KeycloakIntegrationError("User not found", status_code=404)
                    resp.raise_for_status()

            if roles is not None:
                current_roles = await self._get_user_roles(user_id, admin_token)
                if current_roles:
                    await self._remove_roles(user_id, current_roles, admin_token)
                if roles:
                    await self._assign_roles(user_id, roles, admin_token)

            return await self.get_user(user_id)
        except KeycloakIntegrationError:
            raise
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to update Keycloak user")
            raise KeycloakIntegrationError("Failed to update user") from exc

    async def delete_user(self, user_id: str) -> None:
        admin_token = await self._get_admin_token()
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.delete(
                    url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            if resp.status_code == 404:
                raise KeycloakIntegrationError("User not found", status_code=404)
            resp.raise_for_status()
        except KeycloakIntegrationError:
            raise
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to delete Keycloak user")
            raise KeycloakIntegrationError("Failed to delete user") from exc

    async def _assign_roles(self, user_id: str, roles: List[str], admin_token: str) -> None:
        roles_url = f"{self.base_url}/admin/realms/{self.realm}/roles"
        mapping_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    roles_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            resp.raise_for_status()
            available_roles = resp.json()
            payload = [role for role in available_roles if role["name"] in roles]
            if not payload:
                return
            async with httpx.AsyncClient() as client:
                assign_resp = await client.post(
                    mapping_url,
                    json=payload,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            assign_resp.raise_for_status()
        except Exception as exc:  # pragma: no cover
            logger.warning("Failed to assign roles to %s: %s", user_id, exc)

    async def _remove_roles(self, user_id: str, roles: List[str], admin_token: str) -> None:
        roles_url = f"{self.base_url}/admin/realms/{self.realm}/roles"
        mapping_url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    roles_url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            resp.raise_for_status()
            available_roles = resp.json()
            payload = [role for role in available_roles if role["name"] in roles]
            if not payload:
                return
            async with httpx.AsyncClient() as client:
                delete_resp = await client.delete(
                    mapping_url,
                    json=payload,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            delete_resp.raise_for_status()
        except Exception as exc:  # pragma: no cover
            logger.warning("Failed to remove roles from %s: %s", user_id, exc)

    async def _get_user_roles(self, user_id: str, admin_token: str) -> List[str]:
        url = f"{self.base_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {admin_token}"},
                    timeout=10.0,
                )
            resp.raise_for_status()
            return [role["name"] for role in resp.json()]
        except Exception as exc:  # pragma: no cover
            logger.warning("Failed to fetch user roles %s: %s", user_id, exc)
            return []
