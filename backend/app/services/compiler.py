"""Rule DSL compiler and validator"""
from typing import Dict, Any, Tuple
import logging

from app.schemas.rule import RuleDSL
from app.core.errors import RuleValidationError

logger = logging.getLogger(__name__)


def validate_dsl(dsl: RuleDSL) -> None:
    """
    Validate the rule DSL.
    
    Args:
        dsl: Rule DSL to validate
        
    Raises:
        RuleValidationError: If validation fails
    """
    # Check pattern IDs are unique
    pattern_ids = [p.id for p in dsl.patterns.library]
    if len(pattern_ids) != len(set(pattern_ids)):
        raise RuleValidationError("Pattern IDs must be unique")
    
    # Check formula references valid pattern IDs
    formula_refs = _extract_var_references(dsl.patterns.formula)
    for ref in formula_refs:
        if ref not in pattern_ids:
            raise RuleValidationError(f"Formula references unknown pattern ID: {ref}")
    
    # Validate thresholds are monotonic (already done in Pydantic model)
    thresholds = dsl.scoring.thresholds
    if not (thresholds.allow <= thresholds.step_up <= thresholds.hold <= thresholds.block):
        raise RuleValidationError("Thresholds must be monotonic: allow <= step_up <= hold <= block")
    
    # Validate table.include references valid columns
    column_names = [col.name for col in dsl.schema.columns]
    for field in dsl.table.include:
        if field not in column_names:
            raise RuleValidationError(f"table.include references unknown column: {field}")
    
    # Validate primary key fields exist
    for pk_field in dsl.schema.primary_key:
        if pk_field not in column_names:
            raise RuleValidationError(f"primary_key references unknown column: {pk_field}")
    
    logger.info("DSL validation passed", extra={"pattern_count": len(pattern_ids)})


def _extract_var_references(logic: Any) -> set:
    """Extract all {"var": "..."} references from JsonLogic"""
    refs = set()
    
    if isinstance(logic, dict):
        if "var" in logic:
            var_ref = logic["var"]
            if isinstance(var_ref, str):
                refs.add(var_ref)
        for value in logic.values():
            refs.update(_extract_var_references(value))
    elif isinstance(logic, list):
        for item in logic:
            refs.update(_extract_var_references(item))
    
    return refs


def dsl_to_jsonlogic(dsl: RuleDSL) -> Tuple[Dict[str, Dict], Dict[str, Any]]:
    """
    Convert DSL to JsonLogic representation.
    
    Args:
        dsl: Validated Rule DSL
        
    Returns:
        Tuple of (patterns_map, formula_logic)
        - patterns_map: Dict mapping pattern ID to JsonLogic expression
        - formula_logic: Top-level formula as JsonLogic
    """
    # Build pattern map
    patterns_map = {}
    for pattern in dsl.patterns.library:
        patterns_map[pattern.id] = {
            "expr": pattern.expr,
            "severity": pattern.severity,
            "reason": pattern.reason,
            "kind": pattern.kind
        }
    
    # Formula is already in JsonLogic format
    formula_logic = dsl.patterns.formula
    
    logger.info(
        "Compiled DSL to JsonLogic",
        extra={"pattern_count": len(patterns_map)}
    )
    
    return patterns_map, formula_logic

