# 🚀 Quick Start - FraudGuard Docker Setup

## Start Everything in 3 Steps

### Step 1: Navigate to Project Directory

```powershell
cd e:\hackathon\kifiya-hackathon-team-epsilon
```

### Step 2: Start All Services

```powershell
# PowerShell (Windows)
.\docker-start-all.ps1

# OR using docker-compose directly
docker-compose -f docker-compose.unified.yml --env-file .env.docker up -d
```

### Step 3: Wait for Services to Start

Wait **1-2 minutes** for all services to become healthy, then access:

- **Frontend**: http://localhost:3000
- **API Gateway**: http://localhost:8002/docs
- **Backend API**: http://localhost:8000/api/docs
- **Keycloak**: http://localhost:8080

## What Happens Automatically

✅ PostgreSQL starts and creates `fraud_db` and `keycloak` databases  
✅ Keycloak imports realm configuration with test users  
✅ Backend runs Alembic migrations (including your new `003_add_keycloak_id` migration)  
✅ API Gateway connects to Keycloak and Backend  
✅ Frontend proxies API calls through API Gateway  

## Test the Setup

### 1. Check Services are Running

```powershell
docker-compose -f docker-compose.unified.yml ps
```

All services should show "Up (healthy)".

### 2. Test Backend API

```powershell
curl http://localhost:8000/health
```

Should return: `{"status":"healthy","app_name":"FraudGuard","version":"0.1.0"}`

### 3. Test API Gateway

```powershell
curl http://localhost:8002/v1/health
```

### 4. Get Keycloak Admin Token

```powershell
curl -X POST http://localhost:8080/realms/fraud-realm/protocol/openid-connect/token `
  -H "Content-Type: application/x-www-form-urlencoded" `
  -d "grant_type=password" `
  -d "client_id=fraud-gateway" `
  -d "username=admin@fraud.com" `
  -d "password=admin123"
```

### 5. Register an Analyst (Using API Gateway)

```powershell
# First, get admin token from step 4 and save it
$token = "your-access-token-here"

# Register analyst
curl -X POST http://localhost:8002/v1/admin/register-analyst `
  -H "Authorization: Bearer $token" `
  -H "Content-Type: application/json" `
  -d '{
    "username": "test.analyst",
    "email": "test@fraud.com",
    "password": "SecurePass123!",
    "first_name": "Test",
    "last_name": "Analyst",
    "role": "analyst"
  }'
```

## View Logs

```powershell
# All services
docker-compose -f docker-compose.unified.yml logs -f

# Specific service
docker-compose -f docker-compose.unified.yml logs -f backend
```

## Stop Services

```powershell
# PowerShell
.\docker-stop-all.ps1

# OR
docker-compose -f docker-compose.unified.yml down
```

## Troubleshooting

### Services Won't Start

```powershell
# Check if ports are available
netstat -ano | findstr "3000 8000 8002 8080 5432"

# View logs for errors
docker-compose -f docker-compose.unified.yml logs
```

### Database Migration Failed

```powershell
# Check backend logs
docker-compose -f docker-compose.unified.yml logs backend

# Run migration manually
docker exec -it fraudguard-backend alembic upgrade head
```

### Reset Everything

```powershell
# Stop and remove all containers and volumes (⚠️ DELETES DATA)
docker-compose -f docker-compose.unified.yml down -v

# Start fresh
.\docker-start-all.ps1
```

## Next Steps

1. Open frontend: http://localhost:3000
2. Login with test user: `admin@fraud.com` / `admin123`
3. Register analysts via API Gateway
4. Assign cases to analysts
5. Analysts login and view their cases

For detailed documentation, see `DOCKER-SETUP.md`.
