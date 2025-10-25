"""
Health check endpoint.
Provides basic health status and system information.
"""
from fastapi import APIRouter
from typing import Dict, Any
from datetime import datetime

from app.config import settings

router = APIRouter(prefix="/v1", tags=["Health"])


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Health status and system information
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }
