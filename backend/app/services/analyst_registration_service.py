"""Service for admin-driven analyst provisioning."""
from __future__ import annotations

import uuid
import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.schemas.user import UserSyncRequest
from app.schemas.user_registration import AnalystRegistrationRequest, UserRegistrationResponse
from app.services.keycloak_client import KeycloakClient
from app.services.users import sync_user_from_keycloak

logger = logging.getLogger(__name__)


class AnalystRegistrationService:
    def __init__(self, keycloak_client: Optional[KeycloakClient] = None) -> None:
        self.keycloak = keycloak_client or KeycloakClient()

    async def register_analyst(
        self,
        *,
        db: Session,
        registration_request: AnalystRegistrationRequest,
        tenant_id: Optional[str] = None,
    ) -> UserRegistrationResponse:
        derived_tenant_id = tenant_id or f"tenant-{uuid.uuid4().hex[:8]}"

        try:
            keycloak_user = await self.keycloak.create_user(
                username=registration_request.username,
                email=registration_request.email,
                first_name=registration_request.first_name,
                last_name=registration_request.last_name,
                password=registration_request.password,
                tenant_id=derived_tenant_id,
                roles=[registration_request.role],
                enabled=True,
            )
        except Exception as exc:
            logger.warning("Keycloak user creation failed: %s", exc)
            return UserRegistrationResponse(
                status="error",
                message=str(exc),
                username=registration_request.username,
                email=registration_request.email,
            )

        try:
            sync_payload = UserSyncRequest(
                keycloak_id=keycloak_user["user_id"],
                username=registration_request.username,
                email=registration_request.email,
                first_name=registration_request.first_name,
                last_name=registration_request.last_name,
                role=registration_request.role,
                tenant_id=derived_tenant_id,
                enabled=True,
            )
            await sync_user_from_keycloak(db, sync_payload)
        except Exception as exc:  # pragma: no cover
            logger.exception("Backend sync failed after Keycloak user creation")
            return UserRegistrationResponse(
                status="warning",
                message="User created in Keycloak but backend sync failed. Contact administrator.",
                user_id=keycloak_user["user_id"],
                username=registration_request.username,
                email=registration_request.email,
                tenant_id=derived_tenant_id,
            )

        return UserRegistrationResponse(
            status="success",
            message="Analyst registered successfully",
            user_id=keycloak_user["user_id"],
            username=registration_request.username,
            email=registration_request.email,
            tenant_id=derived_tenant_id,
        )
