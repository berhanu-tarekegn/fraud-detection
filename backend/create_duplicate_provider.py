#!/usr/bin/env python3
import httpx
import json

provider_data = {
    "name": "DuplicateIdentityCheck",
    "kind": "customer_identity",
    "base_url": "postgresql://reporter:Robek5rerep8wri9r9ce@104.248.21.114:5432/report_etl",
    "auth_type": "database",
    "credentials": {
        "query_template": """WITH customer_info AS (SELECT id, phone, email, tin_number, id_number, full_name FROM "Customer" WHERE id = :customer_id), phone_dup AS (SELECT COUNT(DISTINCT c.id) - 1 as cnt, ARRAY_AGG(DISTINCT c.id) FILTER (WHERE c.id != :customer_id) as ids, ARRAY_AGG(DISTINCT c.full_name) FILTER (WHERE c.id != :customer_id) as names FROM "Customer" c JOIN customer_info ci ON c.phone = ci.phone WHERE c.phone IS NOT NULL), tin_dup AS (SELECT COUNT(DISTINCT c.id) - 1 as cnt, ARRAY_AGG(DISTINCT c.id) FILTER (WHERE c.id != :customer_id) as ids FROM "Customer" c JOIN customer_info ci ON c.tin_number = ci.tin_number WHERE c.tin_number IS NOT NULL), id_dup AS (SELECT COUNT(DISTINCT c.id) - 1 as cnt FROM "Customer" c JOIN customer_info ci ON c.id_number = ci.id_number WHERE c.id_number IS NOT NULL) SELECT ci.id as customer_id, ci.phone, ci.email, ci.tin_number, ci.id_number, ci.full_name, COALESCE(pd.cnt, 0)::integer as phone_duplicate_count, COALESCE(td.cnt, 0)::integer as tin_duplicate_count, COALESCE(idd.cnt, 0)::integer as id_number_duplicate_count, (COALESCE(pd.cnt, 0) + COALESCE(td.cnt, 0) + COALESCE(idd.cnt, 0))::integer as total_duplicates, CASE WHEN (COALESCE(pd.cnt, 0) + COALESCE(td.cnt, 0) + COALESCE(idd.cnt, 0)) > 0 THEN true ELSE false END as has_duplicates, pd.ids as phone_duplicate_ids, pd.names as phone_duplicate_names FROM customer_info ci LEFT JOIN phone_dup pd ON true LEFT JOIN tin_dup td ON true LEFT JOIN id_dup idd ON true""",
        "feature_mapping": {
            "customer_id": "customer_id",
            "phone": "phone",
            "email": "email",
            "tin_number": "tin_number",
            "id_number": "id_number",
            "full_name": "full_name",
            "phone_duplicate_count": "phone_duplicate_count",
            "tin_duplicate_count": "tin_duplicate_count",
            "id_number_duplicate_count": "id_number_duplicate_count",
            "total_duplicates": "total_duplicates",
            "has_duplicates": "has_duplicates",
            "phone_duplicate_ids": "phone_duplicate_ids",
            "phone_duplicate_names": "phone_duplicate_names"
        }
    },
    "timeout_ms": 3000,
    "retry_count": 1,
    "rate_limit_rps": 10,
    "enabled": True
}

print("Creating DuplicateIdentityCheck provider...")
print("="*60)

try:
    with httpx.Client() as client:
        response = client.post(
            "http://localhost:8000/api/providers",
            json=provider_data,
            headers={"x-api-key": "dev-key-change-me"}
        )
        
        if response.status_code == 201:
            result = response.json()
            print("✅ Provider created successfully!")
            print(f"Name: {result['name']}")
            print(f"Kind: {result['kind']}")
            print(f"Enabled: {result['enabled']}")
            print(f"Created: {result['created_at']}")
        else:
            print(f"❌ Failed to create provider")
            print(f"Status code: {response.status_code}")
            print(f"Response: {response.text}")
            
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "="*60)
print("Testing provider...")

try:
    with httpx.Client() as client:
        test_response = client.post(
            "http://localhost:8000/api/providers/DuplicateIdentityCheck/test",
            json={"payload": {"customer_id": "6895c1cafbf7e494127232d4"}},
            headers={"x-api-key": "dev-key-change-me"}
        )
        
        if test_response.status_code == 200:
            result = test_response.json()
            print("✅ Provider test successful!")
            print(f"Success: {result['success']}")
            print(f"Duration: {result.get('duration_ms')}ms")
            
            if result['features']:
                features = result['features']
                print(f"\nFeatures:")
                print(f"  Customer ID: {features.get('customer_id')}")
                print(f"  Phone: {features.get('phone')}")
                print(f"  Full Name: {features.get('full_name')}")
                print(f"  Has Duplicates: {features.get('has_duplicates')}")
                print(f"  Total Duplicates: {features.get('total_duplicates')}")
                print(f"  Phone Duplicates: {features.get('phone_duplicate_count')}")
                print(f"  TIN Duplicates: {features.get('tin_duplicate_count')}")
        else:
            print(f"❌ Test failed: {test_response.status_code}")
            print(f"Response: {test_response.text}")
            
except Exception as e:
    print(f"❌ Test error: {e}")

