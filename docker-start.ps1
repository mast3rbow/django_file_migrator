#!/usr/bin/env pwsh
# Docker startup script for Django File Migrator
# Usage: .\docker-start.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Django File Migrator - Docker Startup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
Write-Host "Checking Docker..." -ForegroundColor Yellow
$dockerRunning = docker info 2>$null
if (-not $?) {
    Write-Host "ERROR: Docker is not running!" -ForegroundColor Red
    Write-Host "Please start Docker Desktop and try again." -ForegroundColor Yellow
    exit 1
}

Write-Host "✓ Docker is running" -ForegroundColor Green
Write-Host ""

# Check if docker-compose.yml exists
if (-not (Test-Path "docker-compose.yml")) {
    Write-Host "ERROR: docker-compose.yml not found!" -ForegroundColor Red
    Write-Host "Run this script from the project root directory." -ForegroundColor Yellow
    exit 1
}

Write-Host "Building Docker images..." -ForegroundColor Yellow
docker-compose build --no-cache
if (-not $?) {
    Write-Host "ERROR: Docker build failed!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Starting services..." -ForegroundColor Yellow
docker-compose up -d

if (-not $?) {
    Write-Host "ERROR: Failed to start services!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Check if services are running
$webRunning = docker-compose ps web | Select-String "running"
$workerRunning = docker-compose ps worker | Select-String "running"

if ($webRunning -and $workerRunning) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "✓ Services Started Successfully!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Web Application:" -ForegroundColor Cyan
    Write-Host "  URL: http://localhost:8000" -ForegroundColor White
    Write-Host "  Admin: http://localhost:8000/admin/" -ForegroundColor White
    Write-Host ""
    Write-Host "Services:" -ForegroundColor Cyan
    Write-Host "  Web:    Running (~50MB RAM)" -ForegroundColor White
    Write-Host "  Worker: Running (~100MB RAM)" -ForegroundColor White
    Write-Host "  Database: SQLite (db_data/db.sqlite3)" -ForegroundColor White
    Write-Host ""
    Write-Host "Next Steps:" -ForegroundColor Cyan
    Write-Host "  1. Create admin user:" -ForegroundColor White
    Write-Host "     docker-compose exec web python manage.py createsuperuser" -ForegroundColor Gray
    Write-Host "  2. Open http://localhost:8000/admin/" -ForegroundColor Gray
    Write-Host "  3. Configure Dropbox connection" -ForegroundColor Gray
    Write-Host "  4. Configure SharePoint connection" -ForegroundColor Gray
    Write-Host "  5. Start migration!" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Useful Commands:" -ForegroundColor Cyan
    Write-Host "  View logs:           docker-compose logs -f" -ForegroundColor Gray
    Write-Host "  View web logs:       docker-compose logs -f web" -ForegroundColor Gray
    Write-Host "  View worker logs:    docker-compose logs -f worker" -ForegroundColor Gray
    Write-Host "  Stop services:       docker-compose down" -ForegroundColor Gray
    Write-Host "  Django shell:        docker-compose exec web python manage.py shell" -ForegroundColor Gray
    Write-Host "  Database shell:      docker-compose exec web sqlite3 db.sqlite3" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Documentation:" -ForegroundColor Cyan
    Write-Host "  - DOCKER_DEPLOYMENT.md (Docker setup)" -ForegroundColor Gray
    Write-Host "  - QUICKSTART.md (Installation guide)" -ForegroundColor Gray
    Write-Host "  - WORKFLOW.md (First migration steps)" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "WARNING: Services may not have started correctly!" -ForegroundColor Yellow
    Write-Host "Run: docker-compose logs -f" -ForegroundColor Yellow
    Write-Host "to see detailed error messages." -ForegroundColor Yellow
}
