# User Registration with Fraud Detection

## Overview

The API Gateway now includes a user registration endpoint that performs fraud detection checks **before** creating users in Keycloak. This ensures only legitimate users can register in the system.

## Registration Flow

```
Client Registration Request
         ↓
API Gateway (/v1/register)
         ↓
1. Extract user data & IP address
         ↓
2. Send to Fraud Detection Orchestrator
         ↓
3. Evaluate Risk Score
         ↓
   ┌─────────────────────┐
   │  Risk Score Check   │
   └─────────────────────┘
         ↓
   High Risk?
    ↙      ↘
  YES       NO
   ↓         ↓
Reject    Create User
          in Keycloak
             ↓
        Return Success
```

## API Endpoint

### POST /v1/register

**Public endpoint** - No authentication required

Creates a new user after fraud detection validation.

#### Request Body

```json
{
  "username": "john.doe",
  "email": "john.doe@example.com",
  "password": "SecurePassword123!",
  "first_name": "John",
  "last_name": "Doe",
  "tenant_id": "tenant-001",
  "phone_number": "+1234567890",
  "address": "123 Main St, City, Country",
  "date_of_birth": "1990-01-01",
  "government_id": "ABC123456",
  "device_fingerprint": "device_abc123"
}
```

#### Required Fields
- `username`: Unique username (3-50 characters)
- `email`: Valid email address
- `password`: Secure password (min 8 characters)
- `first_name`: First name
- `last_name`: Last name

#### Optional Fields
- `tenant_id`: Tenant identifier (auto-generated if not provided)
- `phone_number`: Phone for verification
- `address`: Physical address
- `date_of_birth`: Date of birth (YYYY-MM-DD)
- `government_id`: Government ID or passport
- `ip_address`: IP address (auto-detected from request)
- `device_fingerprint`: Device identifier

#### Success Response (201 Created)

```json
{
  "status": "success",
  "message": "User registered successfully",
  "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "username": "john.doe",
  "email": "john.doe@example.com",
  "tenant_id": "tenant-001",
  "fraud_check_id": "dec_xyz123",
  "fraud_risk_score": 0.15
}
```

#### Rejection Response (201 Created)

```json
{
  "status": "rejected",
  "message": "Registration rejected: High fraud risk detected",
  "username": "john.doe",
  "email": "john.doe@example.com",
  "tenant_id": "tenant-001",
  "fraud_check_id": "dec_xyz456",
  "fraud_risk_score": 0.85,
  "rejection_reasons": [
    "High fraud risk score",
    "Suspicious device fingerprint",
    "IP address blacklisted"
  ]
}
```

#### Error Response (409 Conflict)

```json
{
  "status": "error",
  "message": "User already exists",
  "detail": "User with username 'john.doe' or email 'john.doe@example.com' already exists",
  "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

## Configuration

### Environment Variables

```bash
# Keycloak Configuration
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=fraud-realm
KEYCLOAK_CLIENT_ID=fraud-gateway
KEYCLOAK_CLIENT_SECRET=your-client-secret-here
KEYCLOAK_ADMIN_USERNAME=admin
KEYCLOAK_ADMIN_PASSWORD=admin

# Orchestrator Service (Service Discovery)
ORCHESTRATOR_URL=http://localhost:8001
ORCHESTRATOR_TIMEOUT=30
ORCHESTRATOR_MAX_RETRIES=3
ORCHESTRATOR_RETRY_DELAY=1.0
```

### Fraud Risk Threshold

The default fraud risk threshold is **0.7** (70%). Users with risk scores above this are automatically rejected.

To customize, edit `app/services/user_registration_service.py`:

```python
class UserRegistrationService:
    FRAUD_SCORE_THRESHOLD = 0.7  # Adjust as needed
```

## Service Discovery

The orchestrator URL is **fully configurable** via the `ORCHESTRATOR_URL` environment variable. This enables:

- **Dynamic service discovery**: Update URL without code changes
- **Load balancing**: Point to different orchestrator instances
- **Environment flexibility**: Different URLs for dev/staging/production
- **Container orchestration**: Use service names in Docker/Kubernetes

### Examples

```bash
# Local development
ORCHESTRATOR_URL=http://localhost:8001

# Docker Compose
ORCHESTRATOR_URL=http://orchestrator:8001

# Kubernetes service
ORCHESTRATOR_URL=http://fraud-orchestrator.default.svc.cluster.local:8001

# External service
ORCHESTRATOR_URL=https://orchestrator.fraud-detection.com
```

## Testing the Registration Flow

### Using cURL

```bash
curl -X POST http://localhost:8000/v1/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "SecurePass123!",
    "first_name": "Test",
    "last_name": "User",
    "phone_number": "+1234567890",
    "address": "123 Test St",
    "date_of_birth": "1990-01-01"
  }'
```

### Using PowerShell

```powershell
$body = @{
    username = "testuser"
    email = "test@example.com"
    password = "SecurePass123!"
    first_name = "Test"
    last_name = "User"
    phone_number = "+1234567890"
    address = "123 Test St"
    date_of_birth = "1990-01-01"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/v1/register" `
    -Method Post `
    -Body $body `
    -ContentType "application/json"
```

### Using Python

```python
import requests

response = requests.post(
    "http://localhost:8000/v1/register",
    json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "SecurePass123!",
        "first_name": "Test",
        "last_name": "User",
        "phone_number": "+1234567890",
        "address": "123 Test St",
        "date_of_birth": "1990-01-01",
    }
)

print(response.json())
```

## Security Considerations

1. **Password Security**: Passwords are stored securely in Keycloak with bcrypt hashing
2. **Fraud Prevention**: All registrations go through fraud detection
3. **Rate Limiting**: Consider adding rate limiting to prevent abuse
4. **Email Verification**: Enable email verification in Keycloak for production
5. **HTTPS**: Always use HTTPS in production
6. **Client Secret**: Rotate Keycloak client secret regularly

## Default User Roles

New users are automatically assigned the **analyst** role. To customize:

Edit `app/services/user_registration_service.py`:

```python
# Assign default role
default_roles = ["analyst"]  # Change as needed
```

## Architecture Benefits

### 1. Authentication & Authorization on Gateway
- ✅ All authenticated endpoints require valid JWT from Keycloak
- ✅ Token validation happens at gateway (single point)
- ✅ Orchestrator doesn't need to handle auth
- ✅ User context (tenant_id, roles) extracted at gateway

### 2. Service Discovery Pattern
- ✅ Orchestrator URL configurable via environment
- ✅ No hard-coded service addresses
- ✅ Easy to swap implementations
- ✅ Supports multiple deployment patterns

### 3. Fraud-First Registration
- ✅ Prevents fraudulent users from entering system
- ✅ Reduces cleanup and security incidents
- ✅ Provides audit trail via fraud check ID
- ✅ Configurable risk thresholds

## Monitoring & Logging

All registration attempts are logged with:
- Username and email
- IP address
- Fraud risk score
- Decision ID for traceability
- Rejection reasons (if applicable)

Example log output:

```json
{
  "timestamp": "2025-10-25T12:00:00Z",
  "level": "INFO",
  "message": "User registration successful",
  "logger": "app.services.user_registration_service",
  "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "username": "john.doe",
  "email": "john.doe@example.com",
  "tenant_id": "tenant-001",
  "fraud_check_id": "dec_xyz123",
  "risk_score": 0.15
}
```

## Next Steps

1. **Deploy the updated gateway**:
   ```bash
   docker-compose down
   docker-compose build api-gateway
   docker-compose up -d
   ```

2. **Configure Keycloak client secret** in Keycloak admin console

3. **Test registration endpoint** with various fraud scenarios

4. **Adjust fraud threshold** based on business requirements

5. **Add custom fraud rules** in the orchestrator service
