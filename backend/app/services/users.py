"""User management service"""
import uuid
import logging
import hashlib
import secrets
from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.user import User, UserActivity
from app.schemas.user import UserCreate, UserUpdate, UserSyncRequest

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()


def generate_api_key() -> str:
    """Generate secure API key"""
    return f"fk_{secrets.token_urlsafe(32)}"


async def create_user(db: Session, user_data: UserCreate) -> User:
    """Create new user"""
    # Check if user exists
    existing = db.query(User).filter(
        (User.username == user_data.username) | (User.email == user_data.email)
    ).first()
    if existing:
        raise ValueError("User with this username or email already exists")
    
    user = User(
        username=user_data.username,
        email=user_data.email,
        full_name=user_data.full_name,
        password_hash=hash_password(user_data.password),
        api_key=generate_api_key(),
        role=user_data.role,
        team=user_data.team,
        is_active=True
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(
        "User created",
        extra={"user_id": str(user.user_id), "username": user_data.username}
    )
    
    return user


async def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Authenticate user"""
    user = db.query(User).filter(User.username == username).first()
    
    if not user or not user.is_active:
        return None
    
    if user.password_hash != hash_password(password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.is_locked = True
        db.commit()
        return None
    
    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.last_login_at = datetime.utcnow()
    db.commit()
    
    logger.info("User authenticated", extra={"user_id": str(user.user_id)})
    
    return user


async def list_users(
    db: Session,
    role: Optional[str] = None,
    team: Optional[str] = None,
    is_active: bool = True,
    limit: int = 100,
    offset: int = 0
) -> List[User]:
    """List users"""
    query = db.query(User).filter(User.is_active == is_active)
    
    if role:
        query = query.filter(User.role == role)
    if team:
        query = query.filter(User.team == team)
    
    return query.limit(limit).offset(offset).all()


async def get_user(db: Session, user_id: uuid.UUID) -> Optional[User]:
    """Get user by ID"""
    return db.query(User).filter(User.user_id == user_id).first()


async def update_user(db: Session, user_id: uuid.UUID, update_data: UserUpdate) -> User:
    """Update user"""
    user = await get_user(db, user_id)
    if not user:
        raise ValueError(f"User not found: {user_id}")
    
    if update_data.email:
        user.email = update_data.email
    if update_data.full_name:
        user.full_name = update_data.full_name
    if update_data.role:
        user.role = update_data.role
    if update_data.team:
        user.team = update_data.team
    if update_data.is_active is not None:
        user.is_active = update_data.is_active
    
    db.commit()
    db.refresh(user)
    
    return user


async def log_activity(
    db: Session,
    user_id: uuid.UUID,
    activity_type: str,
    activity_description: str
) -> UserActivity:
    """Log user activity"""
    activity = UserActivity(
        user_id=user_id,
        activity_type=activity_type,
        activity_description=activity_description
    )
    
    db.add(activity)
    db.commit()
    db.refresh(activity)
    
    return activity


async def sync_user_from_keycloak(db: Session, sync_data: UserSyncRequest) -> User:
    """
    Sync user from Keycloak to backend database.
    Creates new user or updates existing user.
    Called by API Gateway after creating user in Keycloak.
    """
    # Check if user already exists by keycloak_id or email
    existing_user = db.query(User).filter(
        (User.keycloak_id == sync_data.keycloak_id) | 
        (User.email == sync_data.email)
    ).first()
    
    full_name = f"{sync_data.first_name} {sync_data.last_name}"
    
    if existing_user:
        # Update existing user
        existing_user.keycloak_id = sync_data.keycloak_id
        existing_user.username = sync_data.username
        existing_user.email = sync_data.email
        existing_user.full_name = full_name
        existing_user.role = sync_data.role
        existing_user.is_active = sync_data.enabled
        existing_user.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(existing_user)
        
        logger.info(
            "User updated from Keycloak sync",
            extra={"user_id": str(existing_user.user_id), "keycloak_id": sync_data.keycloak_id}
        )
        
        return existing_user
    
    # Create new user
    user = User(
        keycloak_id=sync_data.keycloak_id,
        username=sync_data.username,
        email=sync_data.email,
        full_name=full_name,
        role=sync_data.role,
        password_hash="KEYCLOAK_MANAGED",  # Password managed by Keycloak
        is_active=sync_data.enabled,
        api_key=generate_api_key()  # Generate API key for backend access
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(
        "User created from Keycloak sync",
        extra={"user_id": str(user.user_id), "keycloak_id": sync_data.keycloak_id, "email": sync_data.email}
    )
    
    return user

