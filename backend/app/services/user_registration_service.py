"""Self-service user registration backed by Keycloak."""
from __future__ import annotations

import logging
import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.schemas.user import UserSyncRequest
from app.schemas.user_registration import (
    UserRegistrationRequest,
    UserRegistrationResponse,
)
from app.services.keycloak_client import KeycloakClient
from app.services.users import sync_user_from_keycloak
from app.core.errors import KeycloakIntegrationError

logger = logging.getLogger(__name__)


class UserRegistrationService:
    """Handles public registration flow (Keycloak + backend sync)."""

    def __init__(self, keycloak_client: Optional[KeycloakClient] = None) -> None:
        self.keycloak = keycloak_client or KeycloakClient()

    async def register_user(
        self,
        *,
        db: Session,
        request: UserRegistrationRequest,
    ) -> UserRegistrationResponse:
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
        except KeycloakIntegrationError as exc:
            logger.warning("User registration rejected: %s", exc.detail)
            return UserRegistrationResponse(
                status="error",
                message=exc.detail or exc.args[0],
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
