# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FraudGuard - Rebuild All Services (PowerShell)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "🔄 Rebuilding FraudGuard Platform" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""
Write-Host "This will:" -ForegroundColor White
Write-Host "  1. Stop all running containers" -ForegroundColor White
Write-Host "  2. Rebuild all images from scratch (no cache)" -ForegroundColor White
Write-Host "  3. Start all services" -ForegroundColor White
Write-Host ""

$confirmation = Read-Host "Continue? (y/N)"
if ($confirmation -ne 'y' -and $confirmation -ne 'Y') {
    Write-Host "Cancelled." -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "Step 1/3: Stopping services..." -ForegroundColor Cyan
docker-compose -f docker-compose.unified.yml down

Write-Host ""
Write-Host "Step 2/3: Rebuilding images (this may take several minutes)..." -ForegroundColor Cyan
docker-compose -f docker-compose.unified.yml build --no-cache

Write-Host ""
Write-Host "Step 3/3: Starting services..." -ForegroundColor Cyan
docker-compose -f docker-compose.unified.yml --env-file .env.docker up -d

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "✅ Rebuild complete!" -ForegroundColor Green
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

Write-Host "📊 Service Status:" -ForegroundColor Cyan
docker-compose -f docker-compose.unified.yml ps

Write-Host ""
Write-Host "View logs:" -ForegroundColor Cyan
Write-Host "   docker-compose -f docker-compose.unified.yml logs -f" -ForegroundColor White
Write-Host ""
