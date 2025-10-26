"""Self-service registration workflow."""
from __future__ import annotations

import uuid
import logging
from sqlalchemy.orm import Session

from app.schemas.user import UserSyncRequest
from app.schemas.user_registration import UserRegistrationRequest, UserRegistrationResponse
from app.services.keycloak_client import KeycloakClient
from app.services.users import sync_user_from_keycloak

logger = logging.getLogger(__name__)


class UserRegistrationService:
    def __init__(self, keycloak_client: KeycloakClient | None = None) -> None:
        self.keycloak = keycloak_client or KeycloakClient()

    async def register_user(self, *, db: Session, request: UserRegistrationRequest) -> UserRegistrationResponse:
        tenant_id = request.tenant_id or f"tenant-{uuid.uuid4().hex[:8]}"

        try:
            keycloak_user = await self.keycloak.create_user(
                username=request.username,
                email=request.email,
                first_name=request.first_name,
                last_name=request.last_name,
                password=request.password,
                tenant_id=tenant_id,
                roles=["analyst"],
                enabled=True,
            )
        except Exception as exc:
            logger.warning("Keycloak registration failed: %s", exc)
            return UserRegistrationResponse(
                status="error",
                message=str(exc),
                username=request.username,
                email=request.email,
            )

        try:
            sync_payload = UserSyncRequest(
                keycloak_id=keycloak_user["user_id"],
                username=request.username,
                email=request.email,
                first_name=request.first_name,
                last_name=request.last_name,
                role="analyst",
                tenant_id=tenant_id,
                enabled=True,
            )
            await sync_user_from_keycloak(db, sync_payload)
        except Exception as exc:  # pragma: no cover
            logger.exception("Backend sync failed during public registration")
            return UserRegistrationResponse(
                status="warning",
                message="User created in Keycloak but backend sync failed. Contact administrator.",
                user_id=keycloak_user["user_id"],
                username=request.username,
                email=request.email,
                tenant_id=tenant_id,
            )

        return UserRegistrationResponse(
            status="success",
            message="User registered successfully",
            user_id=keycloak_user["user_id"],
            username=request.username,
            email=request.email,
            tenant_id=tenant_id,
        )
