# Fraud Detection API Gateway

Production-ready FastAPI-based API Gateway for a hybrid fraud detection system with Keycloak authentication.

## Overview

This API Gateway serves as the secure entry point for all client requests to the fraud detection system. It handles authentication, authorization, request routing, and provides a clean interface to the downstream fraud intelligence orchestrator.

### Key Features

- 🔐 **Keycloak Integration**: JWT-based authentication with JWKS validation
- 🏢 **Multi-tenant Support**: Automatic tenant extraction from token claims
- � **Fraud-Protected Registration**: User registration with fraud detection checks
- �🔄 **Resilient Communication**: Retry logic and timeout handling for orchestrator calls
- 🔍 **Service Discovery**: Configurable orchestrator routing via environment variables
- 📊 **Structured Logging**: JSON logging with request correlation IDs
- 🚀 **High Performance**: Async/await throughout with httpx
- 🧪 **Tested**: Comprehensive pytest suite
- 🐳 **Docker Ready**: Complete docker-compose setup with Keycloak

## Architecture

```
Client Request
     ↓
API Gateway (FastAPI)
     ↓
[Request ID Middleware]
     ↓
[Auth Middleware] → Keycloak (JWT Validation)
     ↓
[Tenant Middleware]
     ↓
Business Logic
     ↓
Orchestrator Client → Fraud Intelligence Orchestrator
     ↓
Response
```

## Quick Start

### Prerequisites

- Python 3.11+
- Poetry
- Docker & Docker Compose

### Installation

1. **Clone the repository and navigate to the project:**

```bash
cd api-gateway
```

2. **Install dependencies with Poetry:**

```bash
poetry install
```

3. **Copy environment configuration:**

```bash
cp .env.example .env
```

4. **Start services with Docker Compose:**

```bash
docker-compose up -d
```

This will start:
- API Gateway on `http://localhost:8000`
- Keycloak on `http://localhost:8080`
- PostgreSQL database
- Mock orchestrator service

5. **Wait for services to be healthy:**

```bash
docker-compose ps
```

### Running Locally (Development)

```bash
# Activate Poetry environment
poetry shell

# Run with auto-reload
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Authentication Flow

### 1. Obtain Access Token from Keycloak

The system comes with pre-configured test users:

**Admin User:**
- Username: `admin@fraud.com`
- Password: `admin123`
- Role: `super_admin`
- Tenant: `tenant-001`

**Analyst User:**
- Username: `analyst@fraud.com`
- Password: `analyst123`
- Role: `analyst`
- Tenant: `tenant-001`

**Get token using password grant:**

```bash
curl -X POST http://localhost:8080/realms/fraud-realm/protocol/openid-connect/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=password" \
  -d "client_id=fraud-gateway" \
  -d "username=admin@fraud.com" \
  -d "password=admin123"
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expires_in": 3600,
  "refresh_token": "...",
  "token_type": "Bearer"
}
```

### 2. Use Token to Access Protected Endpoints

```bash
# Store token in variable
export TOKEN="your-access-token-here"

# Call protected endpoint
curl -X GET http://localhost:8000/v1/me \
  -H "Authorization: Bearer $TOKEN"
```

## API Endpoints

### Public Endpoints

#### Health Check

```http
GET /v1/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-10-25T10:30:00Z",
  "service": "Fraud Detection API Gateway",
  "version": "1.0.0",
  "environment": "development"
}
```

#### User Registration (with Fraud Check)

```http
POST /v1/register
Content-Type: application/json
```

**Request:**
```json
{
  "username": "john.doe",
  "email": "john.doe@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe",
  "phone_number": "+1234567890"
}
```

**Success Response:**
```json
{
  "status": "success",
  "message": "User registered successfully",
  "user_id": "a1b2c3d4-...",
  "username": "john.doe",
  "email": "john.doe@example.com",
  "tenant_id": "tenant-001",
  "fraud_check_id": "dec_xyz123",
  "fraud_risk_score": 0.15
}
```

**See [REGISTRATION.md](REGISTRATION.md) for complete registration documentation.**

### Protected Endpoints (Require Authentication)

#### Get Current User Info
```http
GET /v1/me
Authorization: Bearer {token}
```

**Response:**
```json
{
  "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "email": "admin@fraud.com",
  "username": "admin@fraud.com",
  "name": "Admin User",
  "tenant_id": "tenant-001",
  "roles": ["super_admin"]
}
```

#### Create Fraud Decision
```http
POST /v1/decisions
Authorization: Bearer {token}
Content-Type: application/json
```

**Request Body:**
```json
{
  "transaction_id": "txn_123456789",
  "amount": 1500.50,
  "currency": "USD",
  "merchant_id": "merch_abc123",
  "customer_id": "cust_xyz789",
  "metadata": {
    "ip_address": "192.168.1.1",
    "device_id": "device_123",
    "location": "US-CA"
  }
}
```

**Response:**
```json
{
  "transaction_id": "txn_123456789",
  "decision": "approved",
  "risk_score": 0.23,
  "decision_id": "dec_987654321",
  "timestamp": "2025-10-25T10:30:00Z",
  "reasons": ["rule_engine_check", "ml_model_prediction"],
  "metadata": {
    "processed_by": "orchestrator"
  }
}
```

## Error Responses

All errors follow a standard format:

```json
{
  "status": "error",
  "message": "Invalid token",
  "detail": "Signature has expired",
  "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

Common status codes:
- `401 Unauthorized`: Missing or invalid authentication
- `403 Forbidden`: Insufficient permissions
- `400 Bad Request`: Invalid request payload
- `502 Bad Gateway`: Orchestrator service error
- `500 Internal Server Error`: Gateway processing error

## Configuration

All configuration is managed through environment variables (see `.env.example`):

### Core Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `KEYCLOAK_URL` | Keycloak server URL | `http://localhost:8080` |
| `KEYCLOAK_REALM` | Keycloak realm name | `fraud-realm` |
| `KEYCLOAK_CLIENT_ID` | Client ID for gateway | `fraud-gateway` |
| `KEYCLOAK_CLIENT_SECRET` | Client secret for admin operations | - |

### Service Discovery

| Variable | Description | Default |
|----------|-------------|---------|
| `ORCHESTRATOR_URL` | **Orchestrator service URL (configurable routing)** | `http://localhost:8001` |
| `ORCHESTRATOR_TIMEOUT` | Request timeout (seconds) | `30` |
| `ORCHESTRATOR_MAX_RETRIES` | Max retry attempts | `3` |
| `ORCHESTRATOR_RETRY_DELAY` | Initial retry delay (seconds) | `1.0` |

The `ORCHESTRATOR_URL` enables **service discovery** - change the URL to point to different orchestrator instances without code changes. Supports Docker service names, Kubernetes services, or external URLs.

### Other Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging level | `INFO` |
| `LOG_FORMAT` | Log format (json/text) | `json` |

## Project Structure

```
api-gateway/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration management
│   ├── core/
│   │   ├── logging_config.py   # Structured logging setup
│   │   ├── security.py         # JWT validation & JWKS
│   │   └── exceptions.py       # Custom exceptions
│   ├── middleware/
│   │   ├── request_id.py       # Request ID correlation
│   │   ├── auth_middleware.py  # JWT authentication
│   │   └── tenant_middleware.py # Tenant extraction
│   ├── routers/v1/
│   │   ├── health.py           # Health check endpoint
│   │   ├── users.py            # User info endpoint
│   │   └── decisions.py        # Decision endpoint
│   ├── schemas/
│   │   ├── decision_request.py # Request models
│   │   └── decision_response.py # Response models
│   ├── adapters/
│   │   └── orchestrator_client.py # Orchestrator HTTP client
│   └── services/
│       └── gateway_service.py  # Business logic layer
├── tests/
│   ├── test_health.py          # Health endpoint tests
│   └── test_auth.py            # Auth & decision tests
├── Dockerfile                   # Container image
├── docker-compose.yml          # Full stack orchestration
├── realm-export.json           # Keycloak realm config
├── pyproject.toml              # Poetry dependencies
├── .env.example                # Environment template
└── README.md                   # This file
```

## Testing

Run the test suite:

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=app --cov-report=html

# Run specific test file
poetry run pytest tests/test_auth.py -v
```

## Development

### Running Tests in Watch Mode

```bash
poetry run pytest-watch
```

### Accessing Keycloak Admin Console

- URL: `http://localhost:8080/admin`
- Username: `admin`
- Password: `admin`

### Viewing API Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Logs

View gateway logs:

```bash
docker-compose logs -f api-gateway
```

View all service logs:

```bash
docker-compose logs -f
```

## Deployment

### Building the Docker Image

```bash
docker build -t fraud-api-gateway:latest .
```

### Production Considerations

1. **Security:**
   - Set `KEYCLOAK_CLIENT_SECRET` for confidential clients
   - Use HTTPS/TLS in production
   - Configure proper CORS origins
   - Enable Keycloak SSL requirement

2. **Performance:**
   - Adjust `ORCHESTRATOR_TIMEOUT` based on SLA
   - Configure `JWKS_CACHE_TTL` appropriately
   - Use multiple worker processes with Gunicorn

3. **Observability:**
   - Set `LOG_FORMAT=json` for production
   - Integrate with log aggregation (ELK, Datadog)
   - Monitor health endpoints
   - Set up alerting on error rates

4. **High Availability:**
   - Run multiple gateway instances behind load balancer
   - Use external PostgreSQL for Keycloak
   - Configure session replication in Keycloak

## Troubleshooting

### Token Validation Fails

- Verify Keycloak is running: `curl http://localhost:8080/health`
- Check JWKS endpoint: `curl http://localhost:8080/realms/fraud-realm/protocol/openid-connect/certs`
- Verify token hasn't expired
- Check `KEYCLOAK_URL` matches actual Keycloak location

### Orchestrator Connection Errors

- Check orchestrator is running: `docker-compose ps orchestrator`
- Verify `ORCHESTRATOR_URL` is correct
- Check network connectivity between containers
- Review retry settings

### Keycloak Import Issues

- Ensure `realm-export.json` is properly mounted
- Check Keycloak logs: `docker-compose logs keycloak`
- Verify PostgreSQL is healthy before Keycloak starts

## License

MIT

## Support

For issues and questions, please check:
- API Documentation: `http://localhost:8000/docs`
- Keycloak Documentation: https://www.keycloak.org/documentation
- FastAPI Documentation: https://fastapi.tiangolo.com/
