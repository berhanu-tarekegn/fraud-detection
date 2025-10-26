"""Public user registration endpoint."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.user_registration import (
    UserRegistrationRequest,
    UserRegistrationResponse,
)
from app.services.user_registration_service import UserRegistrationService

router = APIRouter(prefix="", tags=["Registration"])


@router.post("/register", response_model=UserRegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    request: UserRegistrationRequest,
    db: Session = Depends(get_db),
) -> UserRegistrationResponse:
    """Register a new end-user."""
    service = UserRegistrationService()
    result = await service.register_user(db=db, request=request)

    if result.status == "error":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.message)

    return result
