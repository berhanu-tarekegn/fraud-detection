"""Rules API endpoints"""
from typing import List, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user, require_role
from app.schemas.rule import (
    RuleCreate,
    RuleCreateResponse,
    RulePublishResponse,
    RuleGet,
    RuleUpdate,
    RuleListResponse,
    BulkDeleteRequest,
    BulkDeleteResponse,
    RulePauseResponse
)
from app.services.rules import create_rule, publish_rule, get_rule, list_rules, update_rule, delete_rule, pause_rule
from app.core.errors import (
    RuleNotFoundError,
    RuleValidationError,
    RuleNotPublishedError
)

router = APIRouter(prefix="/rules", tags=["rules"])


@router.post("", response_model=RuleCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_rule_endpoint(
    request: RuleCreate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Create a new rule in draft status.
    
    Args:
        request: Rule creation request
        
    Returns:
        Rule ID and version
    """
    try:
        rule_id, version = await create_rule(
            db,
            request.name,
            request.owner,
            request.tenant_scope,
            request.dsl
        )
        return RuleCreateResponse(rule_id=rule_id, version=version)
    
    except RuleValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create rule: {str(e)}"
        )


@router.post("/{rule_id}/publish", response_model=RulePublishResponse)
async def publish_rule_endpoint(
    rule_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Publish a rule - compile DSL and create per-rule table.
    
    Args:
        rule_id: Rule UUID
        
    Returns:
        Publication result
    """
    try:
        rule_id, version, table_created = await publish_rule(db, rule_id)
        return RulePublishResponse(
            rule_id=rule_id,
            version=version,
            table_created=table_created
        )
    
    except RuleNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except RuleValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to publish rule: {str(e)}"
        )


@router.get("", response_model=List[RuleListResponse])
async def list_rules_endpoint(
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List all rules with summary information.
    
    Returns:
        List of rules
    """
    try:
        rules = await list_rules(db)
        return rules
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list rules: {str(e)}"
        )


@router.get("/{rule_id}", response_model=RuleGet)
async def get_rule_endpoint(
    rule_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get rule details by ID.
    
    Args:
        rule_id: Rule UUID
        
    Returns:
        Rule details
    """
    try:
        rule_data = await get_rule(db, rule_id)
        return RuleGet(**rule_data)
    
    except RuleNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get rule: {str(e)}"
        )


@router.get("/by-name/{rule_name}", response_model=RuleGet)
async def get_rule_by_name_endpoint(
    rule_name: str,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get rule details by name.
    
    Args:
        rule_name: Rule name
        
    Returns:
        Rule details
    """
    try:
        from app.models.rule import RuleRegistry
        
        rule = db.query(RuleRegistry).filter(RuleRegistry.name == rule_name).first()
        if not rule:
            raise RuleNotFoundError(f"Rule not found: {rule_name}")
        
        rule_data = await get_rule(db, rule.rule_id)
        return RuleGet(**rule_data)
    
    except RuleNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get rule: {str(e)}"
        )


@router.put("/{rule_id}", response_model=RuleCreateResponse)
async def update_rule_endpoint(
    rule_id: UUID,
    request: RuleUpdate,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update a rule (creates new version).
    
    Args:
        rule_id: Rule UUID
        request: Update request
        
    Returns:
        Rule ID and new version number
    """
    try:
        rule_id, version = await update_rule(db, rule_id, request)
        return RuleCreateResponse(rule_id=rule_id, version=version)
    
    except RuleNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except RuleValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update rule: {str(e)}"
        )


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule_endpoint(
    rule_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Delete a rule and all its versions.
    
    Args:
        rule_id: Rule UUID
    """
    try:
        await delete_rule(db, rule_id)
        return None
    
    except RuleNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete rule: {str(e)}"
        )


@router.post("/bulk/delete", response_model=BulkDeleteResponse)
async def bulk_delete_rules_endpoint(
    request: BulkDeleteRequest,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Bulk delete rules by IDs.
    
    Args:
        request: List of rule IDs or names to delete
        
    Returns:
        Number of rules deleted
    """
    deleted_count = 0
    errors = []
    
    from app.models.rule import RuleRegistry
    
    for identifier in request.names:
        try:
            # Try as UUID first
            try:
                rule_id = UUID(identifier)
                rule = db.query(RuleRegistry).filter(RuleRegistry.rule_id == rule_id).first()
            except ValueError:
                # Try as name
                rule = db.query(RuleRegistry).filter(RuleRegistry.name == identifier).first()
            
            if rule:
                await delete_rule(db, rule.rule_id)
                deleted_count += 1
            else:
                errors.append(f"Rule not found: {identifier}")
        except Exception as e:
            errors.append(f"Error deleting {identifier}: {str(e)}")
    
    return BulkDeleteResponse(
        deleted_count=deleted_count,
        errors=errors
    )


@router.patch("/{rule_id}/pause", response_model=RulePauseResponse)
async def pause_rule_endpoint(
    rule_id: UUID,
    db: Session = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Pause/resume a rule.
    
    Args:
        rule_id: Rule UUID
        
    Returns:
        Updated rule status
    """
    try:
        new_status = await pause_rule(db, rule_id)
        return RulePauseResponse(rule_id=rule_id, status=new_status)
    
    except RuleNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to pause/resume rule: {str(e)}"
        )

