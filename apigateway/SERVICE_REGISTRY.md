# API Gateway - Service Registry & Authentication

## Overview

The API Gateway is now a **pure authentication and routing layer** with a dynamic service registry. It handles:

1. **Authentication & Authorization** - Validates Keycloak JWTs and checks user roles
2. **Service Registry** - Manages registered downstream services
3. **Dynamic Routing** - Routes authenticated requests to appropriate services
4. **Service Discovery** - Configurable service endpoints via environment variables

## Architecture

```
Client Request
     ↓
API Gateway
     ↓
[Request ID Middleware]
     ↓
[Auth Middleware] → Validates JWT with Keycloak
     ↓
[Tenant Middleware] → Extracts tenant context
     ↓
[Route Handler]
     ├─> /v1/health → Health Check
     ├─> /v1/me → User Info
     ├─> /v1/services → Service Management (admin)
     └─> /api/{service}/{path} → Proxy to Registered Service
              ↓
         Service Registry
              ↓
         Check Role-Based Access
              ↓
         Forward Request
              ↓
         Downstream Service
```

## API Endpoints

### Authentication Required

All endpoints except `/v1/health` require a valid JWT token from Keycloak.

```http
Authorization: Bearer {your-jwt-token}
```

### 1. User Information

```http
GET /v1/me
```

Returns authenticated user information from JWT token.

**Response:**
```json
{
  "user_id": "a1b2c3d4-...",
  "email": "user@example.com",
  "username": "user@example.com",
  "name": "User Name",
  "tenant_id": "tenant-001",
  "roles": ["analyst"]
}
```

### 2. Service Registry Management

#### List All Services

```http
GET /v1/services
Authorization: Bearer {token}
```

**Response:**
```json
[
  {
    "name": "orchestrator",
    "base_url": "http://orchestrator:8001",
    "timeout": 30,
    "max_retries": 3,
    "retry_delay": 1.0,
    "health_endpoint": "/health",
    "required_roles": null
  }
]
```

#### Get Service Details

```http
GET /v1/services/{service_name}
Authorization: Bearer {token}
```

#### Register New Service (Admin Only)

```http
POST /v1/services
Authorization: Bearer {admin-token}
Content-Type: application/json

{
  "name": "analytics",
  "base_url": "http://analytics-service:8002",
  "timeout": 30,
  "max_retries": 3,
  "retry_delay": 1.0,
  "health_endpoint": "/health",
  "required_roles": ["analyst", "super_admin"]
}
```

**Requires:** `super_admin` role

#### Unregister Service (Admin Only)

```http
DELETE /v1/services/{service_name}
Authorization: Bearer {admin-token}
```

**Requires:** `super_admin` role

#### Check Service Health

```http
GET /v1/services/{service_name}/health
Authorization: Bearer {token}
```

**Response:**
```json
{
  "service": "orchestrator",
  "health": {
    "status": "healthy"
  }
}
```

### 3. Dynamic Proxy Routing

Route requests to any registered service:

```http
{METHOD} /api/{service_name}/{path}
Authorization: Bearer {token}
```

**Examples:**

```bash
# Route to orchestrator service
POST /api/orchestrator/decisions
GET /api/orchestrator/reports

# Route to analytics service (if registered)
GET /api/analytics/dashboard
POST /api/analytics/query

# Route to user-service (if registered)
GET /api/users/profile
PUT /api/users/settings
```

The gateway will:
1. ✅ Validate JWT token
2. ✅ Check if service exists in registry
3. ✅ Verify user has required roles for that service
4. ✅ Forward request with context headers
5. ✅ Return response from downstream service

## Service Discovery & Registration

### Environment Variables

Services are automatically registered from environment variables:

```bash
# Orchestrator (auto-registered)
ORCHESTRATOR_URL=http://orchestrator:8001
ORCHESTRATOR_TIMEOUT=30
ORCHESTRATOR_MAX_RETRIES=3

# Additional services using pattern: SERVICE_{NAME}_URL
SERVICE_ANALYTICS_URL=http://analytics:8002
SERVICE_ANALYTICS_TIMEOUT=45
SERVICE_ANALYTICS_MAX_RETRIES=3

SERVICE_REPORTING_URL=http://reporting:8003
SERVICE_REPORTING_TIMEOUT=60
```

### Dynamic Registration via API

Admins can register services at runtime:

```bash
curl -X POST http://localhost:8000/v1/services \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "fraud-ml",
    "base_url": "http://ml-service:8004",
    "timeout": 120,
    "max_retries": 2,
    "required_roles": ["super_admin"]
  }'
```

## Role-Based Access Control

### Service-Level Access Control

Services can require specific roles:

```json
{
  "name": "admin-panel",
  "base_url": "http://admin:8005",
  "required_roles": ["super_admin"]
}
```

Only users with `super_admin` role can access this service.

### Default Roles

- `super_admin` - Full access to all services and admin functions
- `analyst` - Standard user access to most services

## Request Flow

### 1. Client Makes Request

```http
POST /api/orchestrator/decisions
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{
  "transaction_id": "txn_123",
  "amount": 100.0
}
```

### 2. Gateway Processes Request

- Validates JWT token with Keycloak
- Extracts user info (user_id, tenant_id, roles)
- Looks up "orchestrator" in service registry
- Checks if user has required roles
- Adds context headers:
  - `X-Request-ID`: Request correlation ID
  - `X-Tenant-ID`: User's tenant
  - `X-User-ID`: User's ID

### 3. Gateway Forwards to Service

```http
POST http://orchestrator:8001/decisions
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
X-Tenant-ID: tenant-001
X-User-ID: a1b2c3d4-e5f6-7890-abcd-ef1234567890
Content-Type: application/json

{
  "transaction_id": "txn_123",
  "amount": 100.0
}
```

### 4. Service Processes Request

The downstream service:
- Receives request with user context in headers
- Processes business logic
- Returns response

### 5. Gateway Returns Response

```json
{
  "transaction_id": "txn_123",
  "decision": "approved",
  "decision_id": "dec_xyz"
}
```

## Configuration

### Environment Variables

```bash
# Keycloak Authentication
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=fraud-realm
KEYCLOAK_CLIENT_ID=fraud-gateway

# Service Discovery - Orchestrator (auto-registered)
ORCHESTRATOR_URL=http://localhost:8001
ORCHESTRATOR_TIMEOUT=30
ORCHESTRATOR_MAX_RETRIES=3
ORCHESTRATOR_RETRY_DELAY=1.0

# Additional Services (auto-registered)
SERVICE_ANALYTICS_URL=http://analytics:8002
SERVICE_ANALYTICS_TIMEOUT=45

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

## Benefits of This Architecture

### 1. **Separation of Concerns**
- ✅ Gateway handles ONLY auth + routing
- ✅ Business logic stays in downstream services
- ✅ Each service is independently scalable

### 2. **Dynamic Service Discovery**
- ✅ Add/remove services without code changes
- ✅ Configure via environment variables
- ✅ Runtime registration via API
- ✅ Supports multiple deployment patterns

### 3. **Centralized Authentication**
- ✅ Single point for JWT validation
- ✅ User context propagated to all services
- ✅ Services don't need to handle auth
- ✅ Consistent security across all services

### 4. **Role-Based Routing**
- ✅ Service-level access control
- ✅ Fine-grained permissions
- ✅ Easy to add new roles

### 5. **Observability**
- ✅ Request correlation IDs
- ✅ Structured logging
- ✅ Service health monitoring
- ✅ Complete audit trail

## Example: Adding a New Service

### Option 1: Environment Variables

```bash
# Add to .env or docker-compose.yml
SERVICE_USERPROFILE_URL=http://user-profile:8006
SERVICE_USERPROFILE_TIMEOUT=30
```

Restart gateway → Service auto-registered

### Option 2: Runtime API

```bash
# Admin registers service
curl -X POST http://localhost:8000/v1/services \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "userprofile",
    "base_url": "http://user-profile:8006",
    "timeout": 30,
    "max_retries": 3,
    "required_roles": ["analyst"]
  }'
```

Service immediately available at `/api/userprofile/*`

## Testing

### Test Service Registry

```bash
# Login and get token
TOKEN=$(curl -X POST http://localhost:8080/realms/fraud-realm/protocol/openid-connect/token \
  -d "grant_type=password" \
  -d "client_id=fraud-gateway" \
  -d "username=admin@fraud.com" \
  -d "password=admin123" \
  | jq -r '.access_token')

# List services
curl http://localhost:8000/v1/services \
  -H "Authorization: Bearer $TOKEN"

# Check orchestrator health
curl http://localhost:8000/v1/services/orchestrator/health \
  -H "Authorization: Bearer $TOKEN"
```

### Test Proxy Routing

```bash
# Route to orchestrator
curl -X POST http://localhost:8000/api/orchestrator/decisions \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "txn_123",
    "amount": 100.0,
    "currency": "USD"
  }'
```

## Migration from Old Architecture

### Old Endpoints → New Endpoints

| Old Endpoint | New Endpoint | Notes |
|-------------|-------------|-------|
| `POST /v1/decisions` | `POST /api/orchestrator/decisions` | Routes via proxy |
| `POST /v1/register` | Removed | Move to dedicated user service |
| `GET /v1/me` | `GET /v1/me` | Unchanged |
| `GET /v1/health` | `GET /v1/health` | Unchanged |

### For Downstream Services

Services should use context headers for tenant isolation:

```python
# In your service
@app.post("/decisions")
async def create_decision(request: Request):
    tenant_id = request.headers.get("X-Tenant-ID")
    user_id = request.headers.get("X-User-ID")
    request_id = request.headers.get("X-Request-ID")
    
    # Use tenant_id for data isolation
    # Use user_id for audit logging
    # Use request_id for tracing
```

## Security Best Practices

1. **Always use HTTPS** in production
2. **Rotate Keycloak secrets** regularly
3. **Set service-specific roles** for sensitive services
4. **Monitor failed auth attempts** in logs
5. **Use network policies** to restrict service-to-service communication
6. **Enable rate limiting** for public endpoints

## Troubleshooting

### Service Not Found

```json
{
  "detail": "Service 'myservice' not found in registry"
}
```

**Solution:** Check service is registered:
```bash
curl http://localhost:8000/v1/services -H "Authorization: Bearer $TOKEN"
```

### Insufficient Permissions

```json
{
  "detail": "Insufficient permissions to access 'admin-panel' service"
}
```

**Solution:** Check user roles match service requirements:
```bash
# Check your roles
curl http://localhost:8000/v1/me -H "Authorization: Bearer $TOKEN"

# Check service requirements
curl http://localhost:8000/v1/services/admin-panel -H "Authorization: Bearer $TOKEN"
```

### Service Unhealthy

```json
{
  "service": "orchestrator",
  "health": {
    "status": "unhealthy",
    "error": "Connection refused"
  }
}
```

**Solution:** Check service is running and network is accessible.
