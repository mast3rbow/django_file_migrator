#!/bin/bash
# Docker startup script for Django File Migrator
# Usage: ./docker-start.sh

echo "========================================"
echo "Django File Migrator - Docker Startup"
echo "========================================"
echo ""

# Check if Docker is running
echo "Checking Docker..."
if ! docker info > /dev/null 2>&1; then
    echo "ERROR: Docker is not running!"
    echo "Please start Docker and try again."
    exit 1
fi

echo "✓ Docker is running"
echo ""

# Check if docker-compose.yml exists
if [ ! -f "docker-compose.yml" ]; then
    echo "ERROR: docker-compose.yml not found!"
    echo "Run this script from the project root directory."
    exit 1
fi

echo "Building Docker images..."
docker-compose build --no-cache
if [ $? -ne 0 ]; then
    echo "ERROR: Docker build failed!"
    exit 1
fi

echo ""
echo "Starting services..."
docker-compose up -d

if [ $? -ne 0 ]; then
    echo "ERROR: Failed to start services!"
    exit 1
fi

echo ""
echo "Waiting for services to be ready..."
sleep 5

# Check if services are running
WEB_RUNNING=$(docker-compose ps web | grep -i running | wc -l)
WORKER_RUNNING=$(docker-compose ps worker | grep -i running | wc -l)

if [ "$WEB_RUNNING" -gt 0 ] && [ "$WORKER_RUNNING" -gt 0 ]; then
    echo ""
    echo "========================================"
    echo "✓ Services Started Successfully!"
    echo "========================================"
    echo ""
    echo "Web Application:"
    echo "  URL: http://localhost:8000"
    echo "  Admin: http://localhost:8000/admin/"
    echo ""
    echo "Services:"
    echo "  Web:    Running (~50MB RAM)"
    echo "  Worker: Running (~100MB RAM)"
    echo "  Database: SQLite (db_data/db.sqlite3)"
    echo ""
    echo "Next Steps:"
    echo "  1. Create admin user:"
    echo "     docker-compose exec web python manage.py createsuperuser"
    echo "  2. Open http://localhost:8000/admin/"
    echo "  3. Configure Dropbox connection"
    echo "  4. Configure SharePoint connection"
    echo "  5. Start migration!"
    echo ""
    echo "Useful Commands:"
    echo "  View logs:           docker-compose logs -f"
    echo "  View web logs:       docker-compose logs -f web"
    echo "  View worker logs:    docker-compose logs -f worker"
    echo "  Stop services:       docker-compose down"
    echo "  Django shell:        docker-compose exec web python manage.py shell"
    echo "  Database shell:      docker-compose exec web sqlite3 db.sqlite3"
    echo ""
    echo "Documentation:"
    echo "  - DOCKER_DEPLOYMENT.md (Docker setup)"
    echo "  - QUICKSTART.md (Installation guide)"
    echo "  - WORKFLOW.md (First migration steps)"
    echo ""
else
    echo ""
    echo "WARNING: Services may not have started correctly!"
    echo "Run: docker-compose logs -f"
    echo "to see detailed error messages."
fi
