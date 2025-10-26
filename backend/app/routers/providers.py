"""Providers API endpoints"""
from typing import List, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.schemas.provider import (
    ProviderCreate,
    ProviderResponse,
    ProviderTestRequest,
    ProviderTestResponse,
    ProviderUpdate,
    BulkDeleteRequest,
    BulkDeleteResponse
)
from app.models.provider import Provider
from app.services.enrichment import fetch_features
from app.core.errors import ProviderNotFoundError

router = APIRouter(prefix="/providers", tags=["providers"])


@router.post("", response_model=ProviderResponse, status_code=status.HTTP_201_CREATED)
async def create_provider_endpoint(
    request: ProviderCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(require_role("super_admin", "analyst"))
):
    """
    Create a new provider configuration.
    
    Requires: super_admin or analyst role
    
    Args:
        request: Provider creation request
        db: Database session
        user: Current authenticated user
        
    Returns:
        Created provider
    """
    try:
        # Check if provider with same name exists
        existing = db.query(Provider).filter(Provider.name == request.name).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Provider with name '{request.name}' already exists"
            )
        
        provider = Provider(
            name=request.name,
            kind=request.kind,
            base_url=request.base_url,
            auth_type=request.auth_type,
            credentials=request.credentials,
            timeout_ms=request.timeout_ms,
            retry_count=request.retry_count,
            rate_limit_rps=request.rate_limit_rps,
            enabled=request.enabled
        )
        db.add(provider)
        db.commit()
        db.refresh(provider)
        
        return ProviderResponse(
            provider_id=provider.provider_id,
            name=provider.name,
            kind=provider.kind,
            base_url=provider.base_url,
            auth_type=provider.auth_type,
            timeout_ms=provider.timeout_ms,
            retry_count=provider.retry_count,
            rate_limit_rps=provider.rate_limit_rps,
            enabled=provider.enabled,
            created_at=provider.created_at,
            updated_at=provider.updated_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create provider: {str(e)}"
        )


@router.get("", response_model=List[ProviderResponse])
async def list_providers_endpoint(
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List all providers.
    
    Returns:
        List of providers
    """
    try:
        providers = db.query(Provider).all()
        return [
            ProviderResponse(
                provider_id=p.provider_id,
                name=p.name,
                kind=p.kind,
                base_url=p.base_url,
                auth_type=p.auth_type,
                timeout_ms=p.timeout_ms,
                retry_count=p.retry_count,
                rate_limit_rps=p.rate_limit_rps,
                enabled=p.enabled,
                created_at=p.created_at,
                updated_at=p.updated_at
            )
            for p in providers
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list providers: {str(e)}"
        )


@router.get("/{provider_name}", response_model=ProviderResponse)
async def get_provider_by_name_endpoint(
    provider_name: str,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get a provider by name.
    
    Args:
        provider_name: Provider name
        
    Returns:
        Provider details
    """
    provider = db.query(Provider).filter(Provider.name == provider_name).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Provider not found: {provider_name}"
        )
    
    return ProviderResponse(
        provider_id=provider.provider_id,
        name=provider.name,
        kind=provider.kind,
        base_url=provider.base_url,
        auth_type=provider.auth_type,
        timeout_ms=provider.timeout_ms,
        retry_count=provider.retry_count,
        rate_limit_rps=provider.rate_limit_rps,
        enabled=provider.enabled,
        created_at=provider.created_at,
        updated_at=provider.updated_at
    )


@router.put("/{provider_name}", response_model=ProviderResponse)
async def update_provider_endpoint(
    provider_name: str,
    request: ProviderUpdate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update a provider configuration.
    
    Args:
        provider_name: Provider name
        request: Update request
        
    Returns:
        Updated provider
    """
    provider = db.query(Provider).filter(Provider.name == provider_name).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Provider not found: {provider_name}"
        )
    
    # Update fields if provided
    if request.base_url is not None:
        provider.base_url = request.base_url
    if request.credentials is not None:
        provider.credentials = request.credentials
    if request.timeout_ms is not None:
        provider.timeout_ms = request.timeout_ms
    if request.retry_count is not None:
        provider.retry_count = request.retry_count
    if request.rate_limit_rps is not None:
        provider.rate_limit_rps = request.rate_limit_rps
    if request.enabled is not None:
        provider.enabled = request.enabled
    
    db.commit()
    db.refresh(provider)
    
    return ProviderResponse(
        provider_id=provider.provider_id,
        name=provider.name,
        kind=provider.kind,
        base_url=provider.base_url,
        auth_type=provider.auth_type,
        timeout_ms=provider.timeout_ms,
        retry_count=provider.retry_count,
        rate_limit_rps=provider.rate_limit_rps,
        enabled=provider.enabled,
        created_at=provider.created_at,
        updated_at=provider.updated_at
    )


@router.delete("/{provider_name}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_provider_endpoint(
    provider_name: str,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Delete a provider.
    
    Args:
        provider_name: Provider name
    """
    provider = db.query(Provider).filter(Provider.name == provider_name).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Provider not found: {provider_name}"
        )
    
    db.delete(provider)
    db.commit()
    return None


@router.post("/bulk/delete", response_model=BulkDeleteResponse)
async def bulk_delete_providers_endpoint(
    request: BulkDeleteRequest,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Bulk delete providers by names.
    
    Args:
        request: List of provider names to delete
        
    Returns:
        Number of providers deleted
    """
    deleted_count = 0
    errors = []
    
    for name in request.names:
        provider = db.query(Provider).filter(Provider.name == name).first()
        if provider:
            db.delete(provider)
            deleted_count += 1
        else:
            errors.append(f"Provider not found: {name}")
    
    db.commit()
    
    return BulkDeleteResponse(
        deleted_count=deleted_count,
        errors=errors
    )


@router.patch("/{provider_name}/toggle", response_model=ProviderResponse)
async def toggle_provider_endpoint(
    provider_name: str,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Toggle provider enabled/disabled status.
    
    Args:
        provider_name: Provider name
        
    Returns:
        Updated provider
    """
    provider = db.query(Provider).filter(Provider.name == provider_name).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Provider not found: {provider_name}"
        )
    
    provider.enabled = not provider.enabled
    db.commit()
    db.refresh(provider)
    
    return ProviderResponse(
        provider_id=provider.provider_id,
        name=provider.name,
        kind=provider.kind,
        base_url=provider.base_url,
        auth_type=provider.auth_type,
        timeout_ms=provider.timeout_ms,
        retry_count=provider.retry_count,
        rate_limit_rps=provider.rate_limit_rps,
        enabled=provider.enabled,
        created_at=provider.created_at,
        updated_at=provider.updated_at
    )


@router.post("/{provider_name}/test", response_model=ProviderTestResponse)
async def test_provider_endpoint(
    provider_name: str,
    request: ProviderTestRequest,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Test a provider by making a call with the provided payload.
    
    Args:
        provider_name: Provider name
        request: Test request with payload
        
    Returns:
        Test result with normalized features
    """
    try:
        import time
        start = time.time()
        
        features, error = await fetch_features(
            db,
            provider_name,
            request.payload,
            cache_ttl_sec=60  # Short TTL for test calls
        )
        
        duration_ms = int((time.time() - start) * 1000)
        
        # Check if it was cached
        cached = duration_ms < 10  # If very fast, likely cached
        
        return ProviderTestResponse(
            success=error is None,
            features=features,
            cached=cached,
            duration_ms=duration_ms,
            error=error
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Provider test failed: {str(e)}"
        )


@router.post("/{provider_name}/test-connection", response_model=ProviderTestResponse)
async def test_database_connection_endpoint(
    provider_name: str,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Test database connection for a database provider.
    
    Args:
        provider_name: Provider name
        
    Returns:
        Connection test result
    """
    try:
        from app.services.providers.registry import get_provider_adapter
        from app.services.providers.adapters.database import DatabaseProvider
        
        # Get provider config from database
        provider = db.query(Provider).filter(Provider.name == provider_name).first()
        if not provider:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Provider not found: {provider_name}"
            )
        
        # Create provider adapter
        provider_config = {
            "name": provider.name,
            "kind": provider.kind,
            "base_url": provider.base_url,
            "credentials": provider.credentials,
            "timeout_ms": provider.timeout_ms
        }
        
        adapter = get_provider_adapter(provider_config)
        
        # Check if it's a database provider
        if not isinstance(adapter, DatabaseProvider):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Provider {provider_name} is not a database provider"
            )
        
        # Test connection
        result = await adapter.test_connection()
        
        return ProviderTestResponse(
            success=result.get("success", False),
            features=result,
            cached=False,
            duration_ms=0,
            error=result.get("error") if not result.get("success") else None
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Connection test failed: {str(e)}"
        )

