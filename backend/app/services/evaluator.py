"""Rule evaluation engine"""
from typing import Dict, Any, Tuple, List
import logging

from app.utils.jsonlogic_ext import evaluate_with_custom_ops
from app.core.errors import EvaluationError

logger = logging.getLogger(__name__)


def evaluate_rule(
    patterns_map: Dict[str, Dict],
    formula_logic: Dict[str, Any],
    context: Dict[str, Any],
    features: Dict[str, Any]
) -> Tuple[bool, List[str]]:
    """
    Evaluate a rule against context and features.
    
    Args:
        patterns_map: Map of pattern ID to pattern definition
        formula_logic: Top-level formula as JsonLogic
        context: Context data (from caller)
        features: Feature data (caller + external)
        
    Returns:
        Tuple of (match, matched_pattern_ids)
    """
    # Combine context and features into evaluation data
    eval_data = {
        **context,
        "features": features
    }
    
    # Evaluate each pattern
    pattern_results = {}
    for pattern_id, pattern_def in patterns_map.items():
        try:
            result = evaluate_with_custom_ops(pattern_def["expr"], eval_data)
            pattern_results[pattern_id] = bool(result)
            
            if result:
                logger.debug(
                    f"Pattern matched: {pattern_id}",
                    extra={"pattern_id": pattern_id, "reason": pattern_def["reason"]}
                )
        except Exception as e:
            logger.error(
                f"Error evaluating pattern {pattern_id}: {e}",
                extra={"pattern_id": pattern_id, "error": str(e)}
            )
            pattern_results[pattern_id] = False
    
    # Evaluate formula with pattern results
    try:
        match = evaluate_with_custom_ops(formula_logic, pattern_results)
    except Exception as e:
        raise EvaluationError(f"Error evaluating formula: {e}")
    
    # Get matched pattern IDs
    matched_ids = [pid for pid, result in pattern_results.items() if result]
    
    logger.info(
        "Rule evaluation complete",
        extra={
            "match": bool(match),
            "matched_patterns": matched_ids,
            "total_patterns": len(patterns_map)
        }
    )
    
    return bool(match), matched_ids


def aggregate_score(
    scoring_cfg: Dict[str, Any],
    matched_ids: List[str],
    patterns_map: Dict[str, Dict]
) -> Tuple[int, str, List[str]]:
    """
    Aggregate score from matched patterns and determine decision.
    
    Args:
        scoring_cfg: Scoring configuration from DSL
        matched_ids: List of matched pattern IDs
        patterns_map: Map of pattern ID to pattern definition
        
    Returns:
        Tuple of (score, decision, reasons)
    """
    if not matched_ids:
        return 0, "allow", []
    
    mode = scoring_cfg.get("mode", "max")
    thresholds = scoring_cfg["thresholds"]
    
    # Calculate score
    if mode == "max":
        score = max(patterns_map[pid]["severity"] for pid in matched_ids)
    elif mode == "weighted_sum":
        weights = scoring_cfg.get("weights", {})
        score = sum(
            patterns_map[pid]["severity"] * weights.get(pid, 1.0)
            for pid in matched_ids
        )
        score = int(score)
    else:
        score = 0
    
    # Determine decision
    if score >= thresholds["block"]:
        decision = "block"
    elif score >= thresholds["hold"]:
        decision = "hold"
    elif score >= thresholds["step_up"]:
        decision = "step_up"
    else:
        decision = "allow"
    
    # Collect reasons
    reasons = [patterns_map[pid]["reason"] for pid in matched_ids]
    
    logger.info(
        "Score aggregated",
        extra={
            "mode": mode,
            "score": score,
            "decision": decision,
            "reasons": reasons
        }
    )
    
    return score, decision, reasons

