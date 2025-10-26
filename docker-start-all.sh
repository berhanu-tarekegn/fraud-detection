#!/bin/bash

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FraudGuard - Start All Services
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Starting FraudGuard Platform"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Load environment variables
if [ -f .env.docker ]; then
    echo "✓ Loading environment variables from .env.docker"
    export $(cat .env.docker | grep -v '^#' | xargs)
else
    echo "⚠️  Warning: .env.docker file not found, using defaults"
fi

echo ""
echo "Starting all services with docker-compose..."
docker-compose -f docker-compose.unified.yml up -d

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Services Started!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🌐 Service URLs:"
echo "   Frontend:     http://localhost:${FRONTEND_PORT:-3000}"
echo "   API Gateway:  http://localhost:${GATEWAY_PORT:-8002}/docs"
echo "   Backend API:  http://localhost:${BACKEND_PORT:-8000}/api/docs"
echo "   Keycloak:     http://localhost:${KEYCLOAK_PORT:-8080}"
echo ""
echo "📊 Service Status:"
docker-compose -f docker-compose.unified.yml ps

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📝 Useful Commands:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  View logs:        docker-compose -f docker-compose.unified.yml logs -f"
echo "  View all logs:    docker-compose -f docker-compose.unified.yml logs -f --tail=100"
echo "  Stop services:    ./docker-stop-all.sh"
echo "  Rebuild services: ./docker-rebuild.sh"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "⏳ Waiting for services to be healthy (this may take 1-2 minutes)..."
echo ""

# Follow logs
echo "Following logs (Ctrl+C to exit, services will keep running)..."
docker-compose -f docker-compose.unified.yml logs -f
