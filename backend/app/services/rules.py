"""Rules service"""
import uuid
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.rule import RuleRegistry, RuleVersion
from app.models.index import RuleMatchIndex
from app.schemas.rule import RuleDSL, RuleUpdate
from app.services.compiler import validate_dsl, dsl_to_jsonlogic
from app.services.ddl import ensure_rule_table
from app.services.evaluator import evaluate_rule, aggregate_score
from app.services.features import compose_features
from app.core.errors import (
    RuleNotFoundError,
    RuleValidationError,
    RuleNotPublishedError,
    EvaluationError
)
from app.db.session import engine

logger = logging.getLogger(__name__)


async def create_rule(
    db: Session,
    name: str,
    owner: str,
    tenant_scope: list,
    dsl: RuleDSL
) -> tuple[uuid.UUID, int]:
    """
    Create a new rule in draft status.
    
    Args:
        db: Database session
        name: Rule name
        owner: Rule owner
        tenant_scope: Tenant scope
        dsl: Rule DSL
        
    Returns:
        Tuple of (rule_id, version)
    """
    # Validate DSL
    validate_dsl(dsl)
    
    # Create rule registry entry
    rule = RuleRegistry(
        name=name,
        owner=owner,
        tenant_scope=tenant_scope,
        status="draft"
    )
    db.add(rule)
    db.flush()
    
    # Create initial version
    version = RuleVersion(
        rule_id=rule.rule_id,
        version=1,
        dsl=dsl.model_dump(),
        created_by=owner,
        is_active=False
    )
    db.add(version)
    db.commit()
    
    logger.info(
        "Rule created",
        extra={"rule_id": str(rule.rule_id), "rule_name": name, "rule_version": 1}
    )
    
    return rule.rule_id, 1


async def publish_rule(db: Session, rule_id: uuid.UUID) -> tuple[uuid.UUID, int, bool]:
    """
    Publish a rule - compile DSL and create per-rule table.
    
    Args:
        db: Database session
        rule_id: Rule UUID
        
    Returns:
        Tuple of (rule_id, version, table_created)
    """
    # Load rule
    rule = db.query(RuleRegistry).filter(RuleRegistry.rule_id == rule_id).first()
    if not rule:
        raise RuleNotFoundError(f"Rule not found: {rule_id}")
    
    # Get latest version
    version_record = db.query(RuleVersion).filter(
        RuleVersion.rule_id == rule_id
    ).order_by(RuleVersion.version.desc()).first()
    
    if not version_record:
        raise RuleNotFoundError(f"No version found for rule: {rule_id}")
    
    # Parse and validate DSL
    dsl = RuleDSL(**version_record.dsl)
    validate_dsl(dsl)
    
    # Compile to JsonLogic
    patterns_map, formula_logic = dsl_to_jsonlogic(dsl)
    
    # Store compiled form
    version_record.jsonlogic = {
        "patterns": patterns_map,
        "formula": formula_logic
    }
    version_record.is_active = True
    
    # Update rule status
    rule.status = "published"
    rule.updated_at = datetime.utcnow()
    
    # Create per-rule table
    table_name = ensure_rule_table(engine, str(rule_id), dsl)
    
    db.commit()
    
    logger.info(
        "Rule published",
        extra={
            "rule_id": str(rule_id),
            "version": version_record.version,
            "table": table_name
        }
    )
    
    return rule_id, version_record.version, True


async def get_rule(db: Session, rule_id: uuid.UUID) -> Optional[Dict[str, Any]]:
    """
    Get rule details.
    
    Args:
        db: Database session
        rule_id: Rule UUID
        
    Returns:
        Rule details or None
    """
    rule = db.query(RuleRegistry).filter(RuleRegistry.rule_id == rule_id).first()
    if not rule:
        raise RuleNotFoundError(f"Rule not found: {rule_id}")
    
    # Get active version
    version = db.query(RuleVersion).filter(
        RuleVersion.rule_id == rule_id,
        RuleVersion.is_active == True
    ).first()
    
    if not version:
        # Get latest version even if not active
        version = db.query(RuleVersion).filter(
            RuleVersion.rule_id == rule_id
        ).order_by(RuleVersion.version.desc()).first()
    
    return {
        "rule_id": rule.rule_id,
        "name": rule.name,
        "owner": rule.owner,
        "tenant_scope": rule.tenant_scope,
        "status": rule.status,
        "version": version.version if version else 0,
        "dsl": version.dsl if version else {},
        "jsonlogic": version.jsonlogic if version else None,
        "created_at": rule.created_at,
        "updated_at": rule.updated_at
    }


async def evaluate_rule_request(
    db: Session,
    rule_id: uuid.UUID,
    context: Dict[str, Any],
    features: Dict[str, Any],
    persist: bool
) -> Dict[str, Any]:
    """
    Evaluate a rule against context and features.
    
    Args:
        db: Database session
        rule_id: Rule UUID
        context: Context data
        features: Caller-provided features
        persist: Whether to persist matches
        
    Returns:
        Evaluation result
    """
    # Load rule and active version
    rule = db.query(RuleRegistry).filter(RuleRegistry.rule_id == rule_id).first()
    if not rule:
        raise RuleNotFoundError(f"Rule not found: {rule_id}")
    
    version = db.query(RuleVersion).filter(
        RuleVersion.rule_id == rule_id,
        RuleVersion.is_active == True
    ).first()
    
    if not version:
        raise RuleNotPublishedError(f"Rule not published: {rule_id}")
    
    # Parse DSL
    dsl = RuleDSL(**version.dsl)
    
    # Validate context against schema
    _validate_context(context, dsl)
    
    # Check watchlist for known bad entities (blocklist)
    watchlist_hits = await _check_watchlist_entries(db, context)
    
    # Compose features (caller + external)
    combined_features, external_errors = await compose_features(
        db, dsl, context, features
    )
    
    # Add watchlist features
    combined_features.update(watchlist_hits)
    
    # Get compiled JsonLogic
    jsonlogic = version.jsonlogic
    patterns_map = jsonlogic["patterns"]
    formula_logic = jsonlogic["formula"]
    
    # Evaluate rule
    match, matched_ids = evaluate_rule(
        patterns_map,
        formula_logic,
        context,
        combined_features
    )
    
    # Aggregate score
    score, decision, reasons = aggregate_score(
        dsl.scoring.model_dump(),
        matched_ids,
        patterns_map
    )
    
    # Build evidence
    evidence = {}
    for key in dsl.table.include:
        if key in context:
            evidence[key] = context[key]
    # Add relevant features
    evidence.update(combined_features)
    
    # Persist if requested and matched
    if persist and match:
        await _persist_match(
            db,
            rule_id,
            version.version,
            context,
            score,
            reasons,
            evidence,
            dsl
        )
    
    # Create alert if match and decision warrants it
    alert_id = None
    if match and decision in ["step_up", "hold", "block"]:
        from app.services.alerts import create_alert
        from app.schemas.alert import AlertCreate
        
        # Determine priority based on decision
        priority_map = {
            "step_up": "low",
            "hold": "medium",
            "block": "high"
        }
        
        # Determine if score is critical (>= 90)
        if score >= 90:
            priority = "critical"
        else:
            priority = priority_map.get(decision, "medium")
        
        alert_data = AlertCreate(
            rule_id=rule_id,
            rule_name=rule.name,
            rule_version=version.version,
            customer_id=context.get("customer_id", "unknown"),
            tenant_id=context.get("tenant_id"),
            score=score,
            decision=decision,
            reasons=reasons,
            evidence=evidence,
            priority=priority,
            alert_source="realtime"
        )
        
        alert = await create_alert(db, alert_data)
        alert_id = str(alert.alert_id)
        
        # Auto-add to watchlist if decision is block or score is critical
        if decision == "block" or score >= 90:
            await _auto_add_to_watchlist(db, context, score, decision, rule.name)
        
        logger.info(
            "Alert created from rule evaluation",
            extra={
                "alert_id": alert_id,
                "rule_id": str(rule_id),
                "decision": decision,
                "score": score
            }
        )
    
    return {
        "match": match,
        "score": score,
        "decision": decision,
        "reasons": reasons,
        "evidence": evidence,
        "alert_id": alert_id,
        "meta": {
            "external_errors": external_errors
        }
    }


def _validate_context(context: Dict[str, Any], dsl: RuleDSL):
    """Validate context against rule schema"""
    for column in dsl.schema.columns:
        if column.required and column.name not in context:
            raise EvaluationError(f"Required field missing: {column.name}")
        
        # Type validation (basic)
        if column.name in context:
            value = context[column.name]
            expected_type = column.type
            
            if expected_type == "int" and not isinstance(value, int):
                raise EvaluationError(f"Field {column.name} must be int")
            elif expected_type == "float" and not isinstance(value, (int, float)):
                raise EvaluationError(f"Field {column.name} must be float")
            elif expected_type == "bool" and not isinstance(value, bool):
                raise EvaluationError(f"Field {column.name} must be bool")
            elif expected_type == "string" and not isinstance(value, str):
                raise EvaluationError(f"Field {column.name} must be string")


async def _persist_match(
    db: Session,
    rule_id: uuid.UUID,
    version: int,
    context: Dict[str, Any],
    score: int,
    reasons: list,
    evidence: Dict[str, Any],
    dsl: RuleDSL
):
    """Persist match to per-rule table and global index"""
    # Get primary key values
    pk_values = {pk: context.get(pk) for pk in dsl.schema.primary_key}
    
    customer_id = pk_values.get("customer_id")
    tenant_id = pk_values.get("tenant_id")
    
    if not customer_id or not tenant_id:
        logger.warning("Cannot persist match without customer_id and tenant_id")
        return
    
    # Update global index
    index_entry = db.query(RuleMatchIndex).filter(
        RuleMatchIndex.customer_id == customer_id,
        RuleMatchIndex.tenant_id == tenant_id,
        RuleMatchIndex.rule_id == rule_id
    ).first()
    
    if index_entry:
        index_entry.rule_score = score
        index_entry.is_current = True
        index_entry.last_matched_at = datetime.utcnow()
    else:
        index_entry = RuleMatchIndex(
            customer_id=customer_id,
            tenant_id=tenant_id,
            rule_id=rule_id,
            rule_score=score,
            is_current=True,
            last_matched_at=datetime.utcnow()
        )
        db.add(index_entry)
    
    # Insert/update per-rule table
    table_name = f"rule_{str(rule_id).replace('-', '_')}_matches"
    
    # Build upsert statement
    pk_fields = ", ".join(dsl.schema.primary_key)
    pk_vals = ", ".join([f":{pk}" for pk in dsl.schema.primary_key])
    
    # Build column list
    columns = list(dsl.schema.primary_key) + [
        "is_current", "rule_score", "reasons", "evidence",
        "first_matched_at", "last_matched_at", "source_version"
    ]
    
    # Add data columns
    for col_name in dsl.table.include:
        if col_name not in dsl.schema.primary_key:
            columns.append(col_name)
    
    # Build insert values
    insert_values = {}
    for col in dsl.table.include:
        insert_values[col] = context.get(col)
    
    import json
    
    insert_values.update({
        "is_current": True,
        "rule_score": score,
        "reasons": json.dumps(reasons),
        "evidence": json.dumps(evidence),
        "first_matched_at": datetime.utcnow(),
        "last_matched_at": datetime.utcnow(),
        "source_version": version
    })
    
    # Use raw SQL for upsert
    try:
        with engine.connect() as conn:
            # Simple insert/update logic for MVP
            # Check if exists
            pk_where = " AND ".join([f"{pk} = :{pk}" for pk in dsl.schema.primary_key])
            check_sql = f"SELECT 1 FROM {table_name} WHERE {pk_where}"
            result = conn.execute(text(check_sql), pk_values)
            exists = result.fetchone() is not None
            
            if exists:
                # Update
                set_clause = ", ".join([
                    f"{col} = :{col}" for col in columns
                    if col not in dsl.schema.primary_key
                ])
                # Special handling for first_matched_at - don't update if already set
                set_clause = set_clause.replace(
                    "first_matched_at = :first_matched_at",
                    "first_matched_at = COALESCE(first_matched_at, :first_matched_at)"
                )
                update_sql = f"UPDATE {table_name} SET {set_clause} WHERE {pk_where}"
                conn.execute(text(update_sql), insert_values)
            else:
                # Insert
                cols = ", ".join(columns)
                vals = ", ".join([f":{col}" for col in columns])
                insert_sql = f"INSERT INTO {table_name} ({cols}) VALUES ({vals})"
                conn.execute(text(insert_sql), insert_values)
            
            conn.commit()
    
    except Exception as e:
        logger.error(f"Failed to persist match to {table_name}: {e}")
        # Don't fail the evaluation
    
    db.commit()
    
    logger.info(
        "Match persisted",
        extra={
            "rule_id": str(rule_id),
            "customer_id": customer_id,
            "tenant_id": tenant_id,
            "score": score
        }
    )


async def list_rules(db: Session) -> List[Dict[str, Any]]:
    """
    List all rules with summary information.
    
    Args:
        db: Database session
        
    Returns:
        List of rule summaries
    """
    rules = db.query(RuleRegistry).all()
    
    result = []
    for rule in rules:
        # Get latest version
        version = db.query(RuleVersion).filter(
            RuleVersion.rule_id == rule.rule_id
        ).order_by(RuleVersion.version.desc()).first()
        
        result.append({
            "rule_id": rule.rule_id,
            "name": rule.name,
            "owner": rule.owner,
            "status": rule.status,
            "version": version.version if version else 0,
            "created_at": rule.created_at,
            "updated_at": rule.updated_at
        })
    
    logger.info(f"Listed {len(result)} rules")
    return result


async def update_rule(
    db: Session,
    rule_id: uuid.UUID,
    update_data: RuleUpdate
) -> tuple[uuid.UUID, int]:
    """
    Update a rule by creating a new version.
    
    Args:
        db: Database session
        rule_id: Rule UUID
        update_data: Fields to update
        
    Returns:
        Tuple of (rule_id, new_version)
    """
    # Load rule
    rule = db.query(RuleRegistry).filter(RuleRegistry.rule_id == rule_id).first()
    if not rule:
        raise RuleNotFoundError(f"Rule not found: {rule_id}")
    
    # Update registry fields if provided
    if update_data.name is not None:
        rule.name = update_data.name
    if update_data.owner is not None:
        rule.owner = update_data.owner
    if update_data.tenant_scope is not None:
        rule.tenant_scope = update_data.tenant_scope
    
    rule.updated_at = datetime.utcnow()
    
    # If DSL is updated, create new version
    if update_data.dsl is not None:
        # Validate new DSL
        validate_dsl(update_data.dsl)
        
        # Get current version number
        latest_version = db.query(RuleVersion).filter(
            RuleVersion.rule_id == rule_id
        ).order_by(RuleVersion.version.desc()).first()
        
        new_version_num = (latest_version.version + 1) if latest_version else 1
        
        # Deactivate previous versions
        db.query(RuleVersion).filter(
            RuleVersion.rule_id == rule_id
        ).update({"is_active": False})
        
        # Create new version
        new_version = RuleVersion(
            rule_id=rule_id,
            version=new_version_num,
            dsl=update_data.dsl.model_dump(),
            created_by=update_data.owner or rule.owner,
            is_active=False  # Requires publish
        )
        db.add(new_version)
        
        # Set rule status back to draft if DSL changed
        rule.status = "draft"
        
        version_num = new_version_num
    else:
        # No DSL change, return current version
        latest_version = db.query(RuleVersion).filter(
            RuleVersion.rule_id == rule_id
        ).order_by(RuleVersion.version.desc()).first()
        version_num = latest_version.version if latest_version else 1
    
    db.commit()
    
    logger.info(
        "Rule updated",
        extra={"rule_id": str(rule_id), "new_version": version_num}
    )
    
    return rule_id, version_num


async def delete_rule(db: Session, rule_id: uuid.UUID):
    """
    Delete a rule and all its versions.
    
    Args:
        db: Database session
        rule_id: Rule UUID
    """
    # Load rule
    rule = db.query(RuleRegistry).filter(RuleRegistry.rule_id == rule_id).first()
    if not rule:
        raise RuleNotFoundError(f"Rule not found: {rule_id}")
    
    # Delete all versions
    db.query(RuleVersion).filter(RuleVersion.rule_id == rule_id).delete()
    
    # Delete from match index
    db.query(RuleMatchIndex).filter(RuleMatchIndex.rule_id == rule_id).delete()
    
    # Delete rule registry entry
    db.delete(rule)
    db.commit()
    
    logger.info(
        "Rule deleted",
        extra={"rule_id": str(rule_id), "name": rule.name}
    )


async def pause_rule(db: Session, rule_id: uuid.UUID) -> str:
    """
    Toggle rule status between published and paused.
    
    Args:
        db: Database session
        rule_id: Rule UUID
        
    Returns:
        New status
    """
    rule = db.query(RuleRegistry).filter(RuleRegistry.rule_id == rule_id).first()
    if not rule:
        raise RuleNotFoundError(f"Rule not found: {rule_id}")
    
    # Toggle status
    if rule.status == "published":
        rule.status = "paused"
    elif rule.status == "paused":
        rule.status = "published"
    else:
        raise RuleValidationError(f"Cannot pause/resume rule in status: {rule.status}")
    
    rule.updated_at = datetime.utcnow()
    db.commit()
    
    logger.info(
        f"Rule status changed to {rule.status}",
        extra={"rule_id": str(rule_id), "status": rule.status}
    )
    
    return rule.status


async def _check_watchlist_entries(db: Session, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check if any entity in the context is on the watchlist.
    
    Args:
        db: Database session
        context: Evaluation context containing entity data
        
    Returns:
        Dictionary with watchlist features
    """
    from app.services.watchlists import check_watchlist, record_watchlist_match
    
    watchlist_features = {
        "watchlist_blocklisted": False,
        "watchlist_greylisted": False,
        "watchlist_whitelisted": False,
        "watchlist_hits": []
    }
    
    # Entity types to check
    entity_mappings = {
        "phone": context.get("phone") or context.get("phone_number"),
        "email": context.get("email"),
        "customer_id": context.get("customer_id"),
        "tin": context.get("tin"),
        "customer_number": context.get("customer_number"),
        "ip_address": context.get("ip_address")
    }
    
    # Check each entity type
    for entity_type, entity_value in entity_mappings.items():
        if entity_value:
            # Normalize the value (trim whitespace)
            entity_value = str(entity_value).strip()
            
            entry = await check_watchlist(db, entity_type, entity_value)
            if entry:
                # Record match
                await record_watchlist_match(
                    db,
                    entry.watchlist_id,
                    context.get("customer_id")
                )
                
                # Add to hits
                hit_info = {
                    "entity_type": entity_type,
                    "entity_value": entity_value,
                    "list_type": entry.list_type,
                    "reason": entry.reason
                }
                watchlist_features["watchlist_hits"].append(hit_info)
                
                # Set flags
                if entry.list_type == "blocklist":
                    watchlist_features["watchlist_blocklisted"] = True
                elif entry.list_type == "greylist":
                    watchlist_features["watchlist_greylisted"] = True
                elif entry.list_type == "whitelist":
                    watchlist_features["watchlist_whitelisted"] = True
                
                logger.info(
                    f"Watchlist hit detected: {entity_type}={entity_value} on {entry.list_type}",
                    extra={
                        "entity_type": entity_type,
                        "list_type": entry.list_type,
                        "customer_id": context.get("customer_id")
                    }
                )
    
    return watchlist_features


async def _auto_add_to_watchlist(
    db: Session,
    context: Dict[str, Any],
    score: float,
    decision: str,
    rule_name: str
):
    """
    Automatically add entities to watchlist when high-risk fraud is detected.
    
    Args:
        db: Database session
        context: Evaluation context
        score: Fraud score
        decision: Decision made
        rule_name: Name of the rule that triggered
    """
    from app.services.watchlists import check_watchlist, create_watchlist_entry
    from app.schemas.watchlist import WatchlistCreate
    
    # Entity types to add to watchlist
    entity_mappings = {
        "phone": context.get("phone") or context.get("phone_number"),
        "email": context.get("email"),
        "customer_id": context.get("customer_id"),
        "tin": context.get("tin"),
        "customer_number": context.get("customer_number")
    }
    
    # Determine list type based on score and decision
    if decision == "block" or score >= 90:
        list_type = "blocklist"
    elif score >= 70:
        list_type = "greylist"
    else:
        return  # Don't add to watchlist for low scores
    
    reason = f"Auto-added: {rule_name} (score={score}, decision={decision})"
    
    # Add each entity to watchlist if not already there
    for entity_type, entity_value in entity_mappings.items():
        if entity_value:
            # Normalize the value (trim whitespace)
            entity_value = str(entity_value).strip()
            
            # Check if already on watchlist
            existing = await check_watchlist(db, entity_type, entity_value)
            if not existing:
                # Add to watchlist
                watchlist_data = WatchlistCreate(
                    entity_type=entity_type,
                    entity_value=entity_value,
                    list_type=list_type,
                    reason=reason,
                    created_by="system"
                )
                
                await create_watchlist_entry(db, watchlist_data)
                
                logger.info(
                    f"Entity auto-added to {list_type}: {entity_type}={entity_value}",
                    extra={
                        "entity_type": entity_type,
                        "list_type": list_type,
                        "score": score,
                        "decision": decision
                    }
                )

