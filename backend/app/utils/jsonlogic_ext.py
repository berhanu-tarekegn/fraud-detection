"""Custom JsonLogic operators"""
from typing import Any, List
from json_logic import jsonLogic


def op_any(items: List[Any]) -> bool:
    """Check if any item is truthy"""
    if not isinstance(items, list):
        return bool(items)
    return any(bool(item) for item in items)


def op_all(items: List[Any]) -> bool:
    """Check if all items are truthy"""
    if not isinstance(items, list):
        return bool(items)
    return all(bool(item) for item in items)


def op_not(value: Any) -> bool:
    """Logical NOT"""
    return not bool(value)


def op_coalesce(*args) -> Any:
    """Return first non-null value"""
    for arg in args:
        if arg is not None and arg != "":
            return arg
    return None


def op_exists_in(value: Any, collection: List[Any]) -> bool:
    """Check if value exists in collection"""
    if not isinstance(collection, list):
        return False
    return value in collection


# Register custom operators
_registered = False


def register_custom_operators():
    """Register custom operators with json-logic"""
    global _registered
    if _registered:
        return
    
    # Note: json-logic-qubit doesn't have a direct way to add operators
    # We'll work around this by pre-processing or using the built-in operators
    # For MVP, we'll rely on standard JsonLogic operators:
    # - "and", "or" for boolean logic
    # - "!" for not
    # - "in" for exists_in
    # - We'll handle "any", "all", "coalesce" in preprocessing if needed
    
    _registered = True


def evaluate_with_custom_ops(logic: dict, data: dict) -> Any:
    """
    Evaluate JsonLogic with custom operator support.
    
    For MVP, we use standard JsonLogic operators:
    - Use {"or": [...]} for "any"
    - Use {"and": [...]} for "all"
    - Use {"!": value} for "not"
    - Use {"in": [value, array]} for "existsIn"
    
    Args:
        logic: JsonLogic expression
        data: Data context
        
    Returns:
        Evaluation result
    """
    register_custom_operators()
    
    # Handle custom operators if they appear
    if isinstance(logic, dict):
        # Map custom operators to standard ones
        if "any" in logic:
            logic = {"or": logic["any"]}
        elif "all" in logic:
            logic = {"and": logic["all"]}
        elif "not" in logic:
            logic = {"!": logic["not"]}
        elif "coalesce" in logic:
            # Implement coalesce using if/else chain
            args = logic["coalesce"]
            if not args:
                return None
            # Build nested if-then-else
            result = args[-1]
            for arg in reversed(args[:-1]):
                result = {"if": [{"!=": [arg, None]}, arg, result]}
            logic = result
        elif "existsIn" in logic:
            args = logic["existsIn"]
            if len(args) == 2:
                logic = {"in": [args[0], args[1]]}
    
    return jsonLogic(logic, data)

