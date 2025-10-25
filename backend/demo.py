#!/usr/bin/env python3
"""
Demo script showing the Fraud Intelligence Engine functionality
without requiring a database setup.
"""

import json
from app.schemas.rule import RuleDSL, RuleCreate
from app.services.compiler import validate_dsl, dsl_to_jsonlogic
from app.services.evaluator import evaluate_rule, aggregate_score
from app.utils.jsonlogic_ext import evaluate_with_custom_ops

print("=" * 80)
print("FRAUD INTELLIGENCE ENGINE - DEMO")
print("=" * 80)
print()

# Load sample rule DSL
print("📄 Loading sample rule DSL...")
with open("samples/rule_mvp.json") as f:
    sample_data = json.load(f)

try:
    # Parse and validate DSL using Pydantic
    print("✓ Parsing DSL with Pydantic validation...")
    rule_dsl = RuleDSL(**sample_data["dsl"])
    print(f"  Rule: {sample_data['name']}")
    print(f"  Patterns: {len(rule_dsl.patterns.library)}")
    print(f"  Scoring mode: {rule_dsl.scoring.mode}")
    print()

    # Validate DSL
    print("🔍 Validating DSL structure...")
    validate_dsl(rule_dsl)
    print("✓ DSL validation passed!")
    print()

    # Compile to JsonLogic
    print("⚙️  Compiling DSL to JsonLogic...")
    patterns_map, formula_logic = dsl_to_jsonlogic(rule_dsl)
    print(f"✓ Compiled {len(patterns_map)} patterns")
    print(f"  Pattern IDs: {list(patterns_map.keys())}")
    print()

    # Test Case 1: Fraudulent transaction (both patterns match)
    print("=" * 80)
    print("TEST CASE 1: Fraudulent Transaction (Age > 150 and Duplicate NID)")
    print("=" * 80)
    
    context1 = {
        "customer_id": "C1",
        "tenant_id": "BANK_A",
        "national_id": "N-1",
        "age_years": 172,  # Suspicious age
        "device_id": "D-42"
    }
    
    features1 = {
        "nid_dup_24h": 3,  # Duplicate national ID detected
        "device_reputation_score": 25,  # Low reputation
        "id_blacklisted": True
    }
    
    print("\n📥 Input:")
    print(f"  Context: {json.dumps(context1, indent=4)}")
    print(f"  Features: {json.dumps(features1, indent=4)}")
    
    # Evaluate
    match1, matched_ids1 = evaluate_rule(patterns_map, formula_logic, context1, features1)
    score1, decision1, reasons1 = aggregate_score(
        rule_dsl.scoring.model_dump(),
        matched_ids1,
        patterns_map
    )
    
    print("\n📊 Evaluation Result:")
    print(f"  Match: {match1}")
    print(f"  Score: {score1}")
    print(f"  Decision: {decision1.upper()}")
    print(f"  Reasons: {reasons1}")
    print(f"  Matched Patterns: {matched_ids1}")
    
    # Test Case 2: Legitimate transaction (no patterns match)
    print("\n" + "=" * 80)
    print("TEST CASE 2: Legitimate Transaction")
    print("=" * 80)
    
    context2 = {
        "customer_id": "C2",
        "tenant_id": "BANK_A",
        "national_id": "N-2",
        "age_years": 25,  # Normal age
        "device_id": "D-99"
    }
    
    features2 = {
        "nid_dup_24h": 0,  # No duplicates
        "device_reputation_score": 95,  # High reputation
        "id_blacklisted": False
    }
    
    print("\n📥 Input:")
    print(f"  Context: {json.dumps(context2, indent=4)}")
    print(f"  Features: {json.dumps(features2, indent=4)}")
    
    # Evaluate
    match2, matched_ids2 = evaluate_rule(patterns_map, formula_logic, context2, features2)
    score2, decision2, reasons2 = aggregate_score(
        rule_dsl.scoring.model_dump(),
        matched_ids2,
        patterns_map
    )
    
    print("\n📊 Evaluation Result:")
    print(f"  Match: {match2}")
    print(f"  Score: {score2}")
    print(f"  Decision: {decision2.upper()}")
    print(f"  Reasons: {reasons2}")
    print(f"  Matched Patterns: {matched_ids2}")
    
    # Test Case 3: Moderate risk (only age pattern matches)
    print("\n" + "=" * 80)
    print("TEST CASE 3: Moderate Risk (Only Age Suspicious)")
    print("=" * 80)
    
    context3 = {
        "customer_id": "C3",
        "tenant_id": "BANK_A",
        "national_id": "N-3",
        "age_years": 160,  # Suspicious age
        "device_id": "D-88"
    }
    
    features3 = {
        "nid_dup_24h": 0,  # No duplicates
        "device_reputation_score": 80,
        "id_blacklisted": False
    }
    
    print("\n📥 Input:")
    print(f"  Context: {json.dumps(context3, indent=4)}")
    print(f"  Features: {json.dumps(features3, indent=4)}")
    
    # Evaluate
    match3, matched_ids3 = evaluate_rule(patterns_map, formula_logic, context3, features3)
    score3, decision3, reasons3 = aggregate_score(
        rule_dsl.scoring.model_dump(),
        matched_ids3,
        patterns_map
    )
    
    print("\n📊 Evaluation Result:")
    print(f"  Match: {match3}")
    print(f"  Score: {score3}")
    print(f"  Decision: {decision3.upper()}")
    print(f"  Reasons: {reasons3}")
    print(f"  Matched Patterns: {matched_ids3}")
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"""
✅ Rule Engine Components Working:
  - DSL Validation (Pydantic + Custom Rules)
  - JsonLogic Compilation
  - Pattern Evaluation
  - Score Aggregation
  - Decision Mapping

📋 Test Results:
  Case 1 (Fraudulent): {decision1.upper()} - Score {score1}
  Case 2 (Legitimate): {decision2.upper()} - Score {score2}
  Case 3 (Moderate):   {decision3.upper()} - Score {score3}

🎯 Decision Thresholds:
  Allow:   0-59
  Step Up: 60-74
  Hold:    75-84
  Block:   85+

🚀 Next Steps:
  1. Set up PostgreSQL: brew install postgresql && brew services start postgresql
  2. Run migrations: alembic upgrade head
  3. Start API server: uvicorn app.main:app --reload
  4. Test via API: See README.md for curl examples
    """)

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("=" * 80)

