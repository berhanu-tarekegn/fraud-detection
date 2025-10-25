"""Security utilities - API key authentication"""
from fastapi import Header, HTTPException, status, Depends
from sqlalchemy.orm import Session
from typing import Optional

from app.core.config import settings
from app.db.session import get_db


async def verify_api_key(
    x_api_key: str = Header(...),
    db: Session = Depends(get_db)
) -> str:
    """
    FastAPI dependency that verifies the API key.
    Supports both:
    - Dev API key (from settings)
    - Per-user API keys (from database)
    
    Args:
        x_api_key: API key from header
        db: Database session
        
    Returns:
        The API key if valid
        
    Raises:
        HTTPException: 403 if API key is invalid
    """
    # Check if it's the dev API key
    if x_api_key == settings.API_KEY:
        return x_api_key
    
    # Check if it's a user-specific API key
    from app.models.user import User
    user = db.query(User).filter(
        User.api_key == x_api_key,
        User.is_active == True
    ).first()
    
    if user:
        return x_api_key
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Invalid API key"
    )


def get_current_user(
    x_api_key: str = Header(...),
    db: Session = Depends(get_db)
) -> Optional['User']:
    """
    Get the current user from the API key.
    Returns None if using dev API key.
    
    Args:
        x_api_key: API key from header
        db: Database session
        
    Returns:
        User object or None
    """
    from app.models.user import User
    
    # Dev key doesn't have a specific user
    if x_api_key == settings.API_KEY:
        return None
    
    return db.query(User).filter(
        User.api_key == x_api_key,
        User.is_active == True
    ).first()

