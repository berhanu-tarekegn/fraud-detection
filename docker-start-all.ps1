# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FraudGuard - Start All Services (PowerShell)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "🚀 Starting FraudGuard Platform" -ForegroundColor Green
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

# Load environment variables from .env.docker
if (Test-Path ".env.docker") {
    Write-Host "✓ Loading environment variables from .env.docker" -ForegroundColor Green
    Get-Content .env.docker | ForEach-Object {
        if ($_ -match '^([^#][^=]+)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
        }
    }
} else {
    Write-Host "⚠️  Warning: .env.docker file not found, using defaults" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Starting all services with docker-compose..." -ForegroundColor White
docker-compose -f docker-compose.unified.yml --env-file .env.docker up -d

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "✅ Services Started!" -ForegroundColor Green
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

$frontendPort = if ($env:FRONTEND_PORT) { $env:FRONTEND_PORT } else { "3000" }
$gatewayPort = if ($env:GATEWAY_PORT) { $env:GATEWAY_PORT } else { "8002" }
$backendPort = if ($env:BACKEND_PORT) { $env:BACKEND_PORT } else { "8000" }
$keycloakPort = if ($env:KEYCLOAK_PORT) { $env:KEYCLOAK_PORT } else { "8080" }

Write-Host "🌐 Service URLs:" -ForegroundColor Cyan
Write-Host "   Frontend:     http://localhost:$frontendPort" -ForegroundColor White
Write-Host "   API Gateway:  http://localhost:$gatewayPort/docs" -ForegroundColor White
Write-Host "   Backend API:  http://localhost:$backendPort/api/docs" -ForegroundColor White
Write-Host "   Keycloak:     http://localhost:$keycloakPort" -ForegroundColor White
Write-Host ""

Write-Host "📊 Service Status:" -ForegroundColor Cyan
docker-compose -f docker-compose.unified.yml ps

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "📝 Useful Commands:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  View logs:        docker-compose -f docker-compose.unified.yml logs -f" -ForegroundColor White
Write-Host "  View all logs:    docker-compose -f docker-compose.unified.yml logs -f --tail=100" -ForegroundColor White
Write-Host "  Stop services:    .\docker-stop-all.ps1" -ForegroundColor White
Write-Host "  Rebuild services: .\docker-rebuild.ps1" -ForegroundColor White
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""
Write-Host "⏳ Services are starting up (this may take 1-2 minutes)..." -ForegroundColor Yellow
Write-Host ""
Write-Host "Press Ctrl+C to stop following logs (services will keep running)" -ForegroundColor Yellow
Write-Host ""

# Follow logs
docker-compose -f docker-compose.unified.yml logs -f
