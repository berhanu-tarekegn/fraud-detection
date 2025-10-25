# Fraud Intelligence Engine - MVP

A highly scalable fraud intelligence engine built with FastAPI, PostgreSQL, and a flexible rule DSL.

## Features

- **Rule Management**: Create, publish, and manage fraud detection rules with versioning
- **Dynamic Rule Engine**: JSON-based DSL compiled to JsonLogic for fast evaluation
- **Third-Party Enrichment**: Pluggable provider adapters with caching and rate limiting
- **Per-Rule Match Tables**: Automatically created tables for storing rule matches
- **Audit Logging**: Complete audit trail of provider calls and rule executions

## Tech Stack

- Python 3.11+
- FastAPI
- PostgreSQL with SQLAlchemy 2.x + Alembic
- Pydantic v2 for validation
- JsonLogic for rule evaluation
- httpx for HTTP calls

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL running on localhost:5432
- pip or poetry

### Installation

```bash
# Clone and navigate to the project
cd fraud-backend

# Install dependencies
pip install -e .
pip install -e ".[dev]"  # for development dependencies

# Copy environment file
cp .env.example .env

# Run migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## API Usage

All endpoints require the `x-api-key` header (default: `dev-key-change-me`).

### Create a Rule

```bash
curl -X POST -H "x-api-key: dev-key-change-me" \
  -H "content-type: application/json" \
  -d '{
    "name": "Age Fraud Detection",
    "owner": "fraud-team",
    "tenant_scope": ["*"],
    "dsl": {
      "schema": {
        "primary_key": ["customer_id","tenant_id"],
        "columns": [
          {"name":"customer_id","type":"string","source":"context.customer_id","required":true},
          {"name":"tenant_id","type":"string","source":"context.tenant_id","required":true},
          {"name":"age_years","type":"int","source":"apps.age_years"}
        ]
      },
      "patterns": {
        "library": [
          {"id":"AGE_GT_150","kind":"atomic","expr":{">": [{"var":"age_years"},150]},"severity":60,"reason":"AGE_OUT_OF_RANGE"}
        ],
        "formula": {"var":"AGE_GT_150"}
      },
      "scoring": {
        "mode":"max",
        "thresholds":{"allow":0,"step_up":60,"hold":75,"block":85}
      },
      "table": {"include":["customer_id","tenant_id","age_years"]}
    }
  }' \
  http://localhost:8000/api/rules
```

### Publish a Rule

```bash
curl -X POST -H "x-api-key: dev-key-change-me" \
  http://localhost:8000/api/rules/<RULE_ID>/publish
```

### Add a Provider

```bash
curl -X POST -H "x-api-key: dev-key-change-me" \
  -H "content-type: application/json" \
  -d '{
    "name":"DeviceCheck",
    "kind":"device_reputation",
    "base_url":"https://mock",
    "auth_type":"api_key",
    "credentials":{"api_key":"DEV"},
    "timeout_ms":1200,
    "retry_count":1,
    "rate_limit_rps":10
  }' \
  http://localhost:8000/api/providers
```

### Evaluate a Rule

```bash
curl -X POST -H "x-api-key: dev-key-change-me" \
  -H "content-type: application/json" \
  -d '{
    "context": {
      "customer_id":"C1",
      "tenant_id":"BANK_A",
      "age_years":172
    },
    "persist": true
  }' \
  http://localhost:8000/api/rules/<RULE_ID>/evaluate
```

## Testing

```bash
pytest
```

## Project Structure

```
fraud-backend/
  ├── app/
  │   ├── core/           # Config, logging, security
  │   ├── db/             # Database session and base
  │   ├── models/         # SQLAlchemy models
  │   ├── schemas/        # Pydantic schemas
  │   ├── services/       # Business logic
  │   │   └── providers/  # Provider adapters
  │   ├── routers/        # API endpoints
  │   └── utils/          # Utilities (JsonLogic extensions)
  ├── alembic/            # Database migrations
  └── tests/              # Unit tests
```

## License

Proprietary

