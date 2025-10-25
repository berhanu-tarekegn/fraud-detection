#!/bin/bash

# FraudGuard Docker Quick Start Script

set -e

echo "=========================================="
echo "FraudGuard Docker Deployment"
echo "=========================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "Error: Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Check if .env file exists, if not copy from example
if [ ! -f .env ]; then
    echo "Creating .env file from env.example..."
    if [ -f env.example ]; then
        cp env.example .env
        echo "✓ .env file created"
        echo ""
        echo "⚠️  IMPORTANT: Please review and update the .env file with your configuration"
        echo "   Especially update:"
        echo "   - POSTGRES_PASSWORD"
        echo "   - API_KEY"
        echo ""
        read -p "Press Enter to continue or Ctrl+C to exit and configure .env..."
    else
        echo "Error: env.example file not found"
        exit 1
    fi
else
    echo "✓ .env file found"
fi

echo ""
echo "Validating docker-compose.yml..."
if docker-compose config > /dev/null 2>&1; then
    echo "✓ docker-compose.yml is valid"
else
    echo "✗ docker-compose.yml has errors"
    exit 1
fi

echo ""
echo "Building Docker images..."
docker-compose build

echo ""
echo "Starting services..."
docker-compose up -d

echo ""
echo "Waiting for services to be healthy..."
sleep 5

# Check service status
echo ""
echo "Service Status:"
docker-compose ps

echo ""
echo "=========================================="
echo "FraudGuard Deployment Complete!"
echo "=========================================="
echo ""
echo "Access points:"
echo "  Frontend:  http://localhost:${FRONTEND_PORT:-80}"
echo "  Backend:   http://localhost:${BACKEND_PORT:-8000}"
echo "  API Docs:  http://localhost:${BACKEND_PORT:-8000}/docs"
echo ""
echo "Useful commands:"
echo "  View logs:        docker-compose logs -f"
echo "  Stop services:    docker-compose down"
echo "  Restart services: docker-compose restart"
echo ""
echo "For more information, see README.Docker.md"
echo "=========================================="

