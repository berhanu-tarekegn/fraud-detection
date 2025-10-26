# 🐳 FraudGuard - Docker Setup Guide

Complete Docker-based deployment of the FraudGuard platform with automatic database migrations.

## 📋 Overview

This Docker setup runs all components of the FraudGuard platform:

- **PostgreSQL** - Database for backend and Keycloak
- **Keycloak** - Identity and access management
- **Backend API** - FastAPI fraud detection engine
- **API Gateway** - Authentication and request routing
- **Frontend** - React web application

## 🚀 Quick Start

### Prerequisites

- Docker Desktop installed (Windows/Mac) or Docker Engine + Docker Compose (Linux)
- Ports available: 3000, 5432, 8000, 8002, 8080
- At least 4GB RAM allocated to Docker

### Start All Services

```bash
# On Linux/Mac
chmod +x docker-start-all.sh
./docker-start-all.sh

# On Windows (PowerShell)
docker-compose -f docker-compose.unified.yml --env-file .env.docker up -d
```

### First-Time Setup

The system will automatically:
1. Create PostgreSQL databases (`fraud_db` and `keycloak`)
2. Run Alembic migrations on `fraud_db`
3. Import Keycloak realm configuration
4. Start all services

**Wait 1-2 minutes** for all services to become healthy.

## 🌐 Access Services

Once started, access:

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:3000 | Web UI |
| **API Gateway** | http://localhost:8002/docs | Gateway API docs |
| **Backend API** | http://localhost:8000/api/docs | Backend API docs |
| **Keycloak** | http://localhost:8080 | Identity management |
| **PostgreSQL** | localhost:5432 | Database (use DB client) |

### Default Credentials

**Keycloak Admin:**
- URL: http://localhost:8080
- Username: `admin`
- Password: `admin`

**Test Users (pre-configured in Keycloak):**
- Admin: `admin@fraud.com` / `admin123`
- Analyst: `analyst@fraud.com` / `analyst123`

**Database:**
- Host: `localhost:5432`
- User: `postgres`
- Password: `postgres`
- Databases: `fraud_db`, `keycloak`

## 📊 Service Architecture

```
┌─────────────┐
│  Frontend   │ :3000
│   (React)   │
└──────┬──────┘
       │ /api/*
       ↓
┌─────────────┐
│ API Gateway │ :8002
│  (FastAPI)  │
└──────┬──────┘
       │ Authentication → Keycloak :8080
       │ Requests → Backend :8000
       ↓
┌─────────────┐
│   Backend   │ :8000
│  (FastAPI)  │
└──────┬──────┘
       │
       ↓
┌─────────────┐
│ PostgreSQL  │ :5432
│   (v15)     │
└─────────────┘
```

## 🛠️ Management Commands

### View Logs

```bash
# All services
docker-compose -f docker-compose.unified.yml logs -f

# Specific service
docker-compose -f docker-compose.unified.yml logs -f backend
docker-compose -f docker-compose.unified.yml logs -f apigateway
docker-compose -f docker-compose.unified.yml logs -f frontend
```

### Check Service Status

```bash
docker-compose -f docker-compose.unified.yml ps
```

### Stop Services

```bash
# Using helper script (Linux/Mac)
./docker-stop-all.sh

# Using docker-compose
docker-compose -f docker-compose.unified.yml down
```

### Rebuild Services

```bash
# Using helper script (Linux/Mac)
./docker-rebuild.sh

# Manual rebuild
docker-compose -f docker-compose.unified.yml down
docker-compose -f docker-compose.unified.yml build --no-cache
docker-compose -f docker-compose.unified.yml up -d
```

### Restart Individual Service

```bash
docker-compose -f docker-compose.unified.yml restart backend
docker-compose -f docker-compose.unified.yml restart apigateway
docker-compose -f docker-compose.unified.yml restart frontend
```

## 🗄️ Database Management

### Access PostgreSQL

```bash
# Using docker exec
docker exec -it fraudguard-postgres psql -U postgres -d fraud_db

# Using external client
Host: localhost
Port: 5432
User: postgres
Password: postgres
Database: fraud_db
```

### Run Migrations Manually

```bash
# Access backend container
docker exec -it fraudguard-backend bash

# Inside container
alembic upgrade head
alembic current
alembic history
```

### View Migration Status

```bash
docker exec -it fraudguard-backend alembic current
```

### Reset Database (⚠️ DELETES ALL DATA)

```bash
# Stop services and remove volumes
docker-compose -f docker-compose.unified.yml down -v

# Start fresh
docker-compose -f docker-compose.unified.yml up -d
```

## ⚙️ Configuration

### Environment Variables

Edit `.env.docker` to customize:

```env
# Ports
FRONTEND_PORT=3000
BACKEND_PORT=8000
GATEWAY_PORT=8002
KEYCLOAK_PORT=8080
POSTGRES_PORT=5432

# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# API Keys
API_KEY=your-api-key-here
```

### Change Ports

If ports are already in use, edit `.env.docker`:

```env
FRONTEND_PORT=3001
BACKEND_PORT=8001
GATEWAY_PORT=8003
KEYCLOAK_PORT=8081
POSTGRES_PORT=5433
```

Then rebuild:

```bash
docker-compose -f docker-compose.unified.yml down
docker-compose -f docker-compose.unified.yml up -d
```

## 🔧 Troubleshooting

### Services Won't Start

**Check port conflicts:**
```bash
# Windows
netstat -ano | findstr "3000 8000 8002 8080 5432"

# Linux/Mac
lsof -i :3000 -i :8000 -i :8002 -i :8080 -i :5432
```

**Check Docker resources:**
- Ensure Docker has at least 4GB RAM
- Check disk space: `docker system df`

### Database Connection Failed

```bash
# Check if postgres is healthy
docker-compose -f docker-compose.unified.yml ps postgres

# View postgres logs
docker-compose -f docker-compose.unified.yml logs postgres

# Restart postgres
docker-compose -f docker-compose.unified.yml restart postgres
```

### Migrations Failed

```bash
# View backend logs
docker-compose -f docker-compose.unified.yml logs backend

# Run migrations manually
docker exec -it fraudguard-backend alembic upgrade head

# Check migration status
docker exec -it fraudguard-backend alembic current
```

### Keycloak Not Importing Realm

```bash
# Check if realm-export.json exists
ls apigateway/realm-export.json

# View Keycloak logs
docker-compose -f docker-compose.unified.yml logs keycloak

# Restart Keycloak
docker-compose -f docker-compose.unified.yml restart keycloak
```

### Frontend 502 Bad Gateway

```bash
# Check if API Gateway is running
docker-compose -f docker-compose.unified.yml ps apigateway

# View frontend nginx logs
docker-compose -f docker-compose.unified.yml logs frontend

# Restart frontend
docker-compose -f docker-compose.unified.yml restart frontend
```

## 📦 Data Persistence

All data is stored in Docker volumes:

- `fraudguard-postgres-data` - Database data
- `fraudguard-keycloak-data` - Keycloak configuration

### Backup Data

```bash
# Backup PostgreSQL
docker exec fraudguard-postgres pg_dump -U postgres fraud_db > backup.sql

# Restore PostgreSQL
cat backup.sql | docker exec -i fraudguard-postgres psql -U postgres -d fraud_db
```

### View Volumes

```bash
docker volume ls | grep fraudguard
```

### Remove Volumes (⚠️ DELETES ALL DATA)

```bash
docker-compose -f docker-compose.unified.yml down -v
```

## 🚀 Production Deployment

For production:

1. **Change all passwords** in `.env.docker`
2. **Use strong API keys**
3. **Enable HTTPS** (use `nginx.conf` instead of `nginx.docker.conf`)
4. **Set up SSL certificates**
5. **Configure firewall rules**
6. **Enable production logging**
7. **Set up monitoring**

## 📝 Helper Scripts

| Script | Purpose |
|--------|---------|
| `docker-start-all.sh` | Start all services |
| `docker-stop-all.sh` | Stop all services |
| `docker-rebuild.sh` | Rebuild and restart |

## 🆘 Support

For issues:
1. Check logs: `docker-compose -f docker-compose.unified.yml logs -f`
2. Verify all services are healthy: `docker-compose -f docker-compose.unified.yml ps`
3. Check this troubleshooting guide
4. Review service-specific README files

## 📚 Additional Documentation

- Backend API: `backend/README.md`
- API Gateway: `apigateway/README.md`
- Frontend: `frontend/README.md`
- Main README: `README.md`
