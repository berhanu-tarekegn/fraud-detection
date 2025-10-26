"""User management API endpoints"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.schemas.user import UserCreate, UserResponse, UserUpdate, UserLogin, LoginResponse, UserSyncRequest, AnalystListItem
from app.services.users import create_user, authenticate_user, list_users, get_user, update_user, sync_user_from_keycloak

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user_endpoint(
    request: UserCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Register new user"""
    try:
        user = await create_user(db, request)
        return UserResponse(
            user_id=user.user_id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            team=user.team,
            is_active=user.is_active,
            last_login_at=user.last_login_at,
            created_at=user.created_at
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/login", response_model=LoginResponse)
async def login_user_endpoint(
    request: UserLogin,
    db: Session = Depends(get_db)
):
    """User login"""
    user = await authenticate_user(db, request.username, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials or account locked"
        )
    
    return LoginResponse(
        user_id=user.user_id,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        api_key=user.api_key
    )


@router.get("", response_model=List[UserResponse])
async def list_users_endpoint(
    role: Optional[str] = None,
    team: Optional[str] = None,
    is_active: bool = True,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """List users"""
    try:
        users = await list_users(db, role, team, is_active, limit, offset)
        return [UserResponse(
            user_id=u.user_id,
            username=u.username,
            email=u.email,
            full_name=u.full_name,
            role=u.role,
            team=u.team,
            is_active=u.is_active,
            last_login_at=u.last_login_at,
            created_at=u.created_at
        ) for u in users]
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/analysts", response_model=List[AnalystListItem])
async def get_analysts_endpoint(
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get list of active analysts for case assignment.
    Returns analysts with role='analyst' and is_active=true
    """
    from app.models.user import User
    
    analysts = db.query(User).filter(
        User.role == 'analyst',
        User.is_active == True
    ).order_by(User.full_name).all()
    
    return [AnalystListItem(
        user_id=analyst.user_id,
        full_name=analyst.full_name,
        email=analyst.email,
        team=analyst.team
    ) for analyst in analysts]


@router.get("/{user_id}", response_model=UserResponse)
async def get_user_endpoint(
    user_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Get user by ID"""
    user = await get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User not found: {user_id}")
    
    return UserResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        team=user.team,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at
    )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user_endpoint(
    user_id: UUID,
    request: UserUpdate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """Update user"""
    try:
        user = await update_user(db, user_id, request)
        return UserResponse(
            user_id=user.user_id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            team=user.team,
            is_active=user.is_active,
            last_login_at=user.last_login_at,
            created_at=user.created_at
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/sync", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def sync_user_from_keycloak_endpoint(
    request: UserSyncRequest,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Sync user from Keycloak to backend database.
    Called by API Gateway after creating user in Keycloak.
    Creates new user or updates existing user if already present.
    """
    try:
        user = await sync_user_from_keycloak(db, request)
        return UserResponse(
            user_id=user.user_id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            team=user.team,
            is_active=user.is_active,
            last_login_at=user.last_login_at,
            created_at=user.created_at
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

