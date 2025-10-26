"""Admin endpoints for Keycloak-backed user management."""
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_role
from app.db.session import get_db
from app.schemas.user_registration import (
    AnalystRegistrationRequest,
    UserRegistrationResponse,
)
from app.services.analyst_registration_service import AnalystRegistrationService

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.post("/register-analyst", response_model=UserRegistrationResponse)
async def register_analyst(
    request: AnalystRegistrationRequest,
    db: Session = Depends(get_db),
    admin_user: Dict[str, Any] = Depends(require_role("super_admin", "admin")),
) -> UserRegistrationResponse:
    """Register a new analyst via Keycloak and sync to backend."""
    service = AnalystRegistrationService()
    result = await service.register_analyst(
        db=db,
        registration_request=request,
        tenant_id=admin_user.get("tenant_id"),
    )

    if result.status == "error":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT
            if "exists" in (result.message or "").lower()
            else status.HTTP_400_BAD_REQUEST,
            detail=result.message,
        )

    return result
