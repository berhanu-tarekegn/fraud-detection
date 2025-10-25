# API Gateway - Service Registry Architecture - Implementation Summary

## What Was Implemented

### ✅ Core Components

1. **Service Registry** (`app/core/service_registry.py`)
   - Dynamic service registration and discovery
   - Environment variable-based configuration
   - Role-based service access control
   - Automatic orchestrator registration

2. **Generic Service Client** (`app/adapters/service_client.py`)
   - Unified HTTP client for all downstream services
   - Retry logic with exponential backoff
   - Health check capabilities
   - Configurable timeouts and retries

3. **Dynamic Proxy Router** (`app/routers/v1/proxy.py`)
   - Routes: `/api/{service_name}/{path}`
   - Forwards authenticated requests to registered services
   - Propagates user context via headers (X-User-ID, X-Tenant-ID, X-Request-ID)
   - Role-based access validation

4. **Service Management API** (`app/routers/v1/services.py`)
   - List all services: `GET /v1/services`
   - Get service details: `GET /v1/services/{name}`
   - Register service: `POST /v1/services` (admin only)
   - Unregister service: `DELETE /v1/services/{name}` (admin only)
   - Check health: `GET /v1/services/{name}/health`

## Architecture Flow

```
Client Request → API Gateway
                     ↓
            [Authentication Middleware]
                 (Validates JWT)
                     ↓
            [Authorization Check]
          (Validates roles for service)
                     ↓
            [Service Registry Lookup]
                     ↓
            [Forward to Service]
         (Add context headers: user_id, tenant_id, request_id)
                     ↓
            Downstream Service
```

## Key Features

### 1. **Pure Authentication & Routing Layer**
- Gateway does NOT contain business logic
- All business logic stays in downstream services
- Gateway only validates tokens and routes requests

### 2. **Service Discovery**
Configure services via environment variables:
```bash
# Auto-registered services
ORCHESTRATOR_URL=http://orchestrator:8001

# Additional services
SERVICE_ANALYTICS_URL=http://analytics:8002
SERVICE_REPORTING_URL=http://reporting:8003
```

### 3. **Context Propagation**
Gateway automatically adds headers to forwarded requests:
- `X-Request-ID`: Request correlation
- `X-Tenant-ID`: User's tenant for multi-tenancy
- `X-User-ID`: Authenticated user ID
- All original request headers

### 4. **Role-Based Service Access**
Services can require specific roles:
```json
{
  "name": "admin-api",
  "base_url": "http://admin:8005",
  "required_roles": ["super_admin"]
}
```

## API Usage Examples

### 1. List Registered Services

```bash
curl http://localhost:8000/v1/services \
  -H "Authorization: Bearer $TOKEN"
```

### 2. Route to Orchestrator

```bash
# Old endpoint: POST /v1/decisions
# New endpoint: POST /api/orchestrator/decisions

curl -X POST http://localhost:8000/api/orchestrator/decisions \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "txn_123",
    "amount": 100.0,
    "currency": "USD"
  }'
```

### 3. Register New Service (Admin Only)

```bash
curl -X POST http://localhost:8000/v1/services \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "userservice",
    "base_url": "http://user-service:8010",
    "timeout": 30,
    "max_retries": 3,
    "required_roles": null
  }'
```

### 4. Check Service Health

```bash
curl http://localhost:8000/v1/services/orchestrator/health \
  -H "Authorization: Bearer $TOKEN"
```

**Rationale**: These belong in dedicated services, not in the gateway.

## What Downstream Services Should Do

### Receive Context from Headers

```python
# In your service
@app.post("/decisions")
async def create_decision(request: Request):
    # Gateway provides these headers
    user_id = request.headers.get("X-User-ID")
    tenant_id = request.headers.get("X-Tenant-ID")
    request_id = request.headers.get("X-Request-ID")
    
    # Use for:
    # - Multi-tenant data isolation
    # - Audit logging
    # - Request tracing
    
    return {"decision": "approved"}
```

### No Authentication Needed

Services behind the gateway don't need to:
- Validate JWT tokens (gateway already did)
- Check user roles (gateway already did)
- Handle CORS (gateway handles it)

Services should:
- Trust the gateway's headers
- Implement business logic only
- Return responses to gateway

## Configuration

### Required Environment Variables

```bash
# Keycloak
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=fraud-realm
KEYCLOAK_CLIENT_ID=fraud-gateway

# Orchestrator (auto-registered)
ORCHESTRATOR_URL=http://orchestrator:8001
ORCHESTRATOR_TIMEOUT=30
ORCHESTRATOR_MAX_RETRIES=3
```

### Optional Service Registration

```bash
# Pattern: SERVICE_{NAME}_URL
SERVICE_ANALYTICS_URL=http://analytics:8002
SERVICE_ANALYTICS_TIMEOUT=45

SERVICE_USERPROFILE_URL=http://userprofile:8010
```

## Testing the Gateway

### 1. Get Access Token

```powershell
$response = Invoke-RestMethod -Uri "http://localhost:8080/realms/fraud-realm/protocol/openid-connect/token" `
  -Method Post `
  -Body @{
    grant_type = "password"
    client_id = "fraud-gateway"
    username = "admin@fraud.com"
    password = "admin123"
  } `
  -ContentType "application/x-www-form-urlencoded"

$token = $response.access_token
```

### 2. Test User Info

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/v1/me" `
  -Headers @{ Authorization = "Bearer $token" }
```

### 3. Test Service Registry

```powershell
# List services
Invoke-RestMethod -Uri "http://localhost:8000/v1/services" `
  -Headers @{ Authorization = "Bearer $token" }

# Check orchestrator health
Invoke-RestMethod -Uri "http://localhost:8000/v1/services/orchestrator/health" `
  -Headers @{ Authorization = "Bearer $token" }
```

### 4. Test Proxy Routing

```powershell
# Route to orchestrator
Invoke-RestMethod -Uri "http://localhost:8000/api/orchestrator/decisions" `
  -Method Post `
  -Headers @{ Authorization = "Bearer $token" } `
  -Body (@{
    transaction_id = "txn_123"
    amount = 100.0
    currency = "USD"
  } | ConvertTo-Json) `
  -ContentType "application/json"
```

## Benefits

1. **Clean Architecture**: Gateway has single responsibility (auth + routing)
2. **Scalability**: Each service scales independently
3. **Flexibility**: Add/remove services without code changes
4. **Security**: Centralized authentication, context propagation
5. **Observability**: Request tracing, structured logging
6. **Maintainability**: Clear separation of concerns

## Next Steps

1. **Start the gateway**:
   ```bash
   docker-compose up -d
   ```

2. **Test the endpoints** using examples above

3. **Add your services** via environment variables or API

4. **Update client applications** to use new proxy routes

## Migration Guide

### For Client Applications

| Old Endpoint | New Endpoint |
|-------------|-------------|
| `POST /v1/decisions` | `POST /api/orchestrator/decisions` |
| `GET /v1/me` | `GET /v1/me` (unchanged) |
| `GET /v1/health` | `GET /v1/health` (unchanged) |

### For New Services

1. Deploy your service
2. Register in gateway via environment or API
3. Service is immediately available at `/api/{service_name}/*`
4. Use headers for user context

## Documentation

- **Main README**: `README.md`
- **Service Registry Guide**: `SERVICE_REGISTRY.md`
- **Architecture Diagram**: See above

---

**Status**: ✅ Ready for deployment and testing
