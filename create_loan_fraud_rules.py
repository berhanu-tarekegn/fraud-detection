"""
Create traditional fraud detection rules for loan applications

This script creates 7 fraud detection rules based on the database tables:
- Customer, CustomerBusiness, BlackListedCustomer, CustomerLoan, LoanPayment, CustomerAddress

Rules:
1. Active Loan Detection - Flags if applicant has an existing active loan
2. Phone Variation with Name Similarity - Detects varying phone numbers with similar names
3. Repeat Application Detection - Flags reapplications within 24 hours
4. Blacklist Matching - Checks against BlackListedCustomer table
5. Altered Financial Data - Detects multiple applications with different financial info
6. TIN Mismatch - Validates TIN number against registered business name
7. NID Mismatch - Validates NID against KYC service (dummy for now)
"""

import requests
import json
from datetime import datetime

# API Configuration
BASE_URL = "http://localhost:8000"
LOGIN_URL = f"{BASE_URL}/auth/login"
RULE_URL = f"{BASE_URL}/rules"

# Login credentials (use admin account)
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin123"


def get_auth_token():
    """Get authentication token"""
    response = requests.post(
        LOGIN_URL,
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        }
    )
    response.raise_for_status()
    return response.json()["access_token"]


def create_rule(token: str, rule_data: dict):
    """Create a rule via API"""
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        RULE_URL,
        headers=headers,
        json=rule_data
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Created rule: {rule_data['name']}")
        print(f"   Rule ID: {result['rule_id']}, Version: {result['version']}")
        return result
    else:
        print(f"❌ Failed to create rule: {rule_data['name']}")
        print(f"   Status: {response.status_code}")
        print(f"   Error: {response.text}")
        return None


def publish_rule(token: str, rule_id: str):
    """Publish a rule"""
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        f"{RULE_URL}/{rule_id}/publish",
        headers=headers
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Published rule {rule_id}")
        return result
    else:
        print(f"❌ Failed to publish rule {rule_id}")
        print(f"   Status: {response.status_code}")
        print(f"   Error: {response.text}")
        return None


# Rule 1: Active Loan Detection
RULE_1_ACTIVE_LOAN = {
    "name": "Active Loan Detection",
    "owner": "system",
    "tenant_scope": ["*"],
    "dsl": {
        "schema": {
            "primary_key": ["customer_id", "application_id"],
            "columns": [
                {"name": "customer_id", "type": "string", "source": "context.customer_id", "required": True},
                {"name": "application_id", "type": "string", "source": "context.application_id", "required": True},
                {"name": "full_name", "type": "string", "source": "context.full_name", "required": True},
                {"name": "nid", "type": "string", "source": "context.nid", "required": False},
                {"name": "has_active_loan", "type": "bool", "source": "apps.has_active_loan", "required": True}
            ]
        },
        "patterns": {
            "library": [
                {
                    "id": "p1_active_loan",
                    "kind": "atomic",
                    "expr": {
                        "==": [{"var": "has_active_loan"}, True]
                    },
                    "severity": 85,
                    "reason": "Customer has an existing active loan"
                }
            ],
            "formula": {"var": "p1_active_loan"}
        },
        "external": {
            "features": [
                {
                    "provider": "check_active_loans",
                    "cache_ttl_sec": 300,
                    "payload": {
                        "customer_id": "{customer_id}"
                    }
                }
            ]
        },
        "scoring": {
            "mode": "max",
            "thresholds": {
                "allow": 0,
                "step_up": 60,
                "hold": 75,
                "block": 85
            }
        },
        "table": {
            "include": ["customer_id", "application_id", "full_name", "nid", "has_active_loan"]
        }
    }
}


# Rule 2: Phone Variation with Name Similarity
RULE_2_PHONE_VARIATION = {
    "name": "Phone Variation with Name Similarity",
    "owner": "system",
    "tenant_scope": ["*"],
    "dsl": {
        "schema": {
            "primary_key": ["customer_id", "application_id"],
            "columns": [
                {"name": "customer_id", "type": "string", "source": "context.customer_id", "required": True},
                {"name": "application_id", "type": "string", "source": "context.application_id", "required": True},
                {"name": "phone", "type": "string", "source": "context.phone", "required": True},
                {"name": "full_name", "type": "string", "source": "context.full_name", "required": True},
                {"name": "gender", "type": "string", "source": "context.gender", "required": True},
                {"name": "similar_name_diff_phone", "type": "bool", "source": "apps.similar_name_diff_phone", "required": True}
            ]
        },
        "patterns": {
            "library": [
                {
                    "id": "p2_phone_variation",
                    "kind": "atomic",
                    "expr": {
                        "==": [{"var": "similar_name_diff_phone"}, True]
                    },
                    "severity": 75,
                    "reason": "Customer has varying phone numbers with similar name/gender"
                }
            ],
            "formula": {"var": "p2_phone_variation"}
        },
        "external": {
            "features": [
                {
                    "provider": "check_phone_variations",
                    "cache_ttl_sec": 300,
                    "payload": {
                        "full_name": "{full_name}",
                        "gender": "{gender}",
                        "phone": "{phone}"
                    }
                }
            ]
        },
        "scoring": {
            "mode": "max",
            "thresholds": {
                "allow": 0,
                "step_up": 60,
                "hold": 75,
                "block": 85
            }
        },
        "table": {
            "include": ["customer_id", "application_id", "phone", "full_name", "gender", "similar_name_diff_phone"]
        }
    }
}


# Rule 3: Repeat Application Detection (24 hours)
RULE_3_REPEAT_APPLICATION = {
    "name": "Repeat Application Detection",
    "owner": "system",
    "tenant_scope": ["*"],
    "dsl": {
        "schema": {
            "primary_key": ["customer_id", "application_id"],
            "columns": [
                {"name": "customer_id", "type": "string", "source": "context.customer_id", "required": True},
                {"name": "application_id", "type": "string", "source": "context.application_id", "required": True},
                {"name": "application_timestamp", "type": "datetime", "source": "context.application_timestamp", "required": True},
                {"name": "recent_application_within_24h", "type": "bool", "source": "apps.recent_application_within_24h", "required": True}
            ]
        },
        "patterns": {
            "library": [
                {
                    "id": "p3_repeat_app",
                    "kind": "atomic",
                    "expr": {
                        "==": [{"var": "recent_application_within_24h"}, True]
                    },
                    "severity": 80,
                    "reason": "Customer reapplied within 24 hours"
                }
            ],
            "formula": {"var": "p3_repeat_app"}
        },
        "external": {
            "features": [
                {
                    "provider": "check_recent_applications",
                    "cache_ttl_sec": 60,
                    "payload": {
                        "customer_id": "{customer_id}",
                        "application_timestamp": "{application_timestamp}"
                    }
                }
            ]
        },
        "scoring": {
            "mode": "max",
            "thresholds": {
                "allow": 0,
                "step_up": 60,
                "hold": 75,
                "block": 85
            }
        },
        "table": {
            "include": ["customer_id", "application_id", "application_timestamp", "recent_application_within_24h"]
        }
    }
}


# Rule 4: Blacklist Matching
RULE_4_BLACKLIST = {
    "name": "Blacklist Matching",
    "owner": "system",
    "tenant_scope": ["*"],
    "dsl": {
        "schema": {
            "primary_key": ["customer_id", "application_id"],
            "columns": [
                {"name": "customer_id", "type": "string", "source": "context.customer_id", "required": True},
                {"name": "application_id", "type": "string", "source": "context.application_id", "required": True},
                {"name": "full_name", "type": "string", "source": "context.full_name", "required": True},
                {"name": "phone", "type": "string", "source": "context.phone", "required": True},
                {"name": "nid", "type": "string", "source": "context.nid", "required": False},
                {"name": "tin", "type": "string", "source": "context.tin", "required": False},
                {"name": "is_blacklisted", "type": "bool", "source": "apps.is_blacklisted", "required": True}
            ]
        },
        "patterns": {
            "library": [
                {
                    "id": "p4_blacklist",
                    "kind": "atomic",
                    "expr": {
                        "==": [{"var": "is_blacklisted"}, True]
                    },
                    "severity": 95,
                    "reason": "Customer found in blacklist database"
                }
            ],
            "formula": {"var": "p4_blacklist"}
        },
        "external": {
            "features": [
                {
                    "provider": "check_blacklist",
                    "cache_ttl_sec": 600,
                    "payload": {
                        "full_name": "{full_name}",
                        "phone": "{phone}",
                        "nid": "{nid}",
                        "tin": "{tin}"
                    }
                }
            ]
        },
        "scoring": {
            "mode": "max",
            "thresholds": {
                "allow": 0,
                "step_up": 60,
                "hold": 75,
                "block": 85
            }
        },
        "table": {
            "include": ["customer_id", "application_id", "full_name", "phone", "nid", "tin", "is_blacklisted"]
        }
    }
}


# Rule 5: Altered Financial Data
RULE_5_ALTERED_FINANCIAL = {
    "name": "Altered Financial Data Detection",
    "owner": "system",
    "tenant_scope": ["*"],
    "dsl": {
        "schema": {
            "primary_key": ["customer_id", "application_id"],
            "columns": [
                {"name": "customer_id", "type": "string", "source": "context.customer_id", "required": True},
                {"name": "application_id", "type": "string", "source": "context.application_id", "required": True},
                {"name": "annual_income", "type": "float", "source": "context.annual_income", "required": True},
                {"name": "annual_profit", "type": "float", "source": "context.annual_profit", "required": True},
                {"name": "current_capital", "type": "float", "source": "context.current_capital", "required": True},
                {"name": "has_inconsistent_financials", "type": "bool", "source": "apps.has_inconsistent_financials", "required": True}
            ]
        },
        "patterns": {
            "library": [
                {
                    "id": "p5_altered_financials",
                    "kind": "atomic",
                    "expr": {
                        "==": [{"var": "has_inconsistent_financials"}, True]
                    },
                    "severity": 85,
                    "reason": "Customer submitted multiple applications with significantly different financial data"
                }
            ],
            "formula": {"var": "p5_altered_financials"}
        },
        "external": {
            "features": [
                {
                    "provider": "check_financial_consistency",
                    "cache_ttl_sec": 300,
                    "payload": {
                        "customer_id": "{customer_id}",
                        "annual_income": "{annual_income}",
                        "annual_profit": "{annual_profit}",
                        "current_capital": "{current_capital}"
                    }
                }
            ]
        },
        "scoring": {
            "mode": "max",
            "thresholds": {
                "allow": 0,
                "step_up": 60,
                "hold": 75,
                "block": 85
            }
        },
        "table": {
            "include": ["customer_id", "application_id", "annual_income", "annual_profit", "current_capital", "has_inconsistent_financials"]
        }
    }
}


# Rule 6: TIN Mismatch Detection
RULE_6_TIN_MISMATCH = {
    "name": "TIN Mismatch Detection",
    "owner": "system",
    "tenant_scope": ["*"],
    "dsl": {
        "schema": {
            "primary_key": ["customer_id", "application_id"],
            "columns": [
                {"name": "customer_id", "type": "string", "source": "context.customer_id", "required": True},
                {"name": "application_id", "type": "string", "source": "context.application_id", "required": True},
                {"name": "tin", "type": "string", "source": "context.tin", "required": True},
                {"name": "business_name", "type": "string", "source": "context.business_name", "required": True},
                {"name": "tin_mismatch", "type": "bool", "source": "apps.tin_mismatch", "required": True}
            ]
        },
        "patterns": {
            "library": [
                {
                    "id": "p6_tin_mismatch",
                    "kind": "atomic",
                    "expr": {
                        "==": [{"var": "tin_mismatch"}, True]
                    },
                    "severity": 90,
                    "reason": "TIN number does not match registered business name"
                }
            ],
            "formula": {"var": "p6_tin_mismatch"}
        },
        "external": {
            "features": [
                {
                    "provider": "verify_tin",
                    "cache_ttl_sec": 600,
                    "payload": {
                        "tin": "{tin}",
                        "business_name": "{business_name}"
                    }
                }
            ]
        },
        "scoring": {
            "mode": "max",
            "thresholds": {
                "allow": 0,
                "step_up": 60,
                "hold": 75,
                "block": 85
            }
        },
        "table": {
            "include": ["customer_id", "application_id", "tin", "business_name", "tin_mismatch"]
        }
    }
}


# Rule 7: NID Mismatch Detection (with KYC service)
RULE_7_NID_MISMATCH = {
    "name": "NID Mismatch Detection",
    "owner": "system",
    "tenant_scope": ["*"],
    "dsl": {
        "schema": {
            "primary_key": ["customer_id", "application_id"],
            "columns": [
                {"name": "customer_id", "type": "string", "source": "context.customer_id", "required": True},
                {"name": "application_id", "type": "string", "source": "context.application_id", "required": True},
                {"name": "nid", "type": "string", "source": "context.nid", "required": True},
                {"name": "full_name", "type": "string", "source": "context.full_name", "required": True},
                {"name": "birth_date", "type": "datetime", "source": "context.birth_date", "required": True},
                {"name": "nid_mismatch", "type": "bool", "source": "apps.nid_mismatch", "required": True}
            ]
        },
        "patterns": {
            "library": [
                {
                    "id": "p7_nid_mismatch",
                    "kind": "atomic",
                    "expr": {
                        "==": [{"var": "nid_mismatch"}, True]
                    },
                    "severity": 95,
                    "reason": "NID does not match KYC service data"
                }
            ],
            "formula": {"var": "p7_nid_mismatch"}
        },
        "external": {
            "features": [
                {
                    "provider": "verify_nid_kyc",
                    "cache_ttl_sec": 600,
                    "payload": {
                        "nid": "{nid}",
                        "full_name": "{full_name}",
                        "birth_date": "{birth_date}"
                    }
                }
            ]
        },
        "scoring": {
            "mode": "max",
            "thresholds": {
                "allow": 0,
                "step_up": 60,
                "hold": 75,
                "block": 85
            }
        },
        "table": {
            "include": ["customer_id", "application_id", "nid", "full_name", "birth_date", "nid_mismatch"]
        }
    }
}


def main():
    """Main function to create all rules"""
    print("🚀 Creating Loan Fraud Detection Rules...")
    print("=" * 60)
    
    # Get authentication token
    try:
        token = get_auth_token()
        print("✅ Authenticated successfully\n")
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
        return
    
    # List of all rules
    rules = [
        RULE_1_ACTIVE_LOAN,
        RULE_2_PHONE_VARIATION,
        RULE_3_REPEAT_APPLICATION,
        RULE_4_BLACKLIST,
        RULE_5_ALTERED_FINANCIAL,
        RULE_6_TIN_MISMATCH,
        RULE_7_NID_MISMATCH
    ]
    
    created_rules = []
    
    # Create each rule
    for i, rule in enumerate(rules, 1):
        print(f"\n📝 Creating Rule {i}/7: {rule['name']}")
        print("-" * 60)
        result = create_rule(token, rule)
        if result:
            created_rules.append(result)
    
    print("\n" + "=" * 60)
    print(f"✅ Successfully created {len(created_rules)}/{len(rules)} rules")
    
    # Optionally publish rules
    if created_rules:
        print("\n⚠️  Rules created but NOT published (draft status)")
        print("To publish rules, run:")
        for rule in created_rules:
            print(f"  POST /rules/{rule['rule_id']}/publish")
    
    print("\n📊 Summary:")
    for i, rule in enumerate(created_rules, 1):
        print(f"  {i}. {rules[i-1]['name']}")
        print(f"     ID: {rule['rule_id']}")
        print(f"     Version: {rule['version']}")


if __name__ == "__main__":
    main()
