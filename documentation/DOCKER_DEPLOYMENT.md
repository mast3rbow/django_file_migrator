# Docker Deployment Guide

Run Django File Migrator in Docker containers with SQLite + database worker setup.

---

## Quick Start (Local Development)

### 1. Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop) (Windows/Mac) or Docker Engine (Linux)
- Docker Compose (included with Docker Desktop)

### 2. Start the Application

```bash
# Build and start both web and worker services
docker-compose up -d

# View logs
docker-compose logs -f

# View specific service
docker-compose logs -f web
docker-compose logs -f worker
```

### 3. Access the Application

- **Web Application**: http://localhost:8000
- **Django Admin**: http://localhost:8000/admin/
- **Default Admin Credentials**: (Create during first setup or use Django admin)

### 4. Create Admin User

```bash
docker-compose exec web python manage.py createsuperuser
```

### 5. Stop the Application

```bash
# Stop both services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Your Machine                          │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────┐           ┌──────────────────┐  │
│  │   Web Service    │           │ Worker Service   │  │
│  │  (Django 4.2.8)  │◄─────────►│  (django-q2)     │  │
│  │  Port 8000       │ shared    │  Background      │  │
│  │  runserver       │ SQLite    │  Tasks Async     │  │
│  │  ~50MB RAM       │ database  │  ~100MB RAM      │  │
│  └──────────────────┘           └──────────────────┘  │
│           ▲                              ▲             │
│           │                              │             │
│           └──────────────────────────────┘             │
│                   db_data/                             │
│              (SQLite database)                         │
│               ~5-50MB storage                          │
│                                                         │
└─────────────────────────────────────────────────────────┘

Total Memory: ~200-250MB
Total Storage: ~100-200MB
External Dependencies: None (SQLite embedded)
```

---

## Configuration

### Environment Variables

Configure in `docker-compose.yml` under `environment:` sections:

| Variable | Purpose | Default |
|----------|---------|---------|
| `DEBUG` | Django debug mode | `True` (dev only) |
| `SECRET_KEY` | Django secret | `dev-secret-key-...` |
| `ENCRYPTION_KEY` | Credential encryption | Must set for production |
| `ALLOWED_HOSTS` | Allowed hostnames | `localhost,127.0.0.1,0.0.0.0` |

### Change Encryption Key

Generate a new encryption key:

```bash
docker-compose exec web python manage.py generate_encryption_key
```

Or in `docker-compose.yml`:

```yaml
environment:
  ENCRYPTION_KEY: "your-generated-key-here"
```

### Persist Database

Database is stored in `./db_data/` directory. Survives restarts:

```bash
# Data persists after
docker-compose down
docker-compose up

# Clear database (WARNING: destructive)
docker-compose down -v
```

---

## Common Tasks

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f web
docker-compose logs -f worker

# Last 100 lines
docker-compose logs --tail=100

# Follow new logs
docker-compose logs -f --tail=50
```

### Database Shell

```bash
# Access Django shell
docker-compose exec web python manage.py shell

# Inside shell
>>> from migration.models import Customer
>>> Customer.objects.all()
```

### Database Migrations

```bash
# Run migrations
docker-compose exec web python manage.py migrate

# Create new migration
docker-compose exec web python manage.py makemigrations

# Check migration status
docker-compose exec web python manage.py showmigrations
```

### Admin Commands

```bash
# Create superuser
docker-compose exec web python manage.py createsuperuser

# Change password
docker-compose exec web python manage.py changepassword <username>

# Clear cache
docker-compose exec web python manage.py clear_cache

# Collect static files
docker-compose exec web python manage.py collectstatic --noinput
```

### Check Task Queue

```bash
# View running tasks
docker-compose exec web python manage.py shell
>>> from django_q.models import Task
>>> Task.objects.filter(stopped__isnull=True).count()  # Running
>>> Task.objects.count()  # Total
```

### Monitor Services

```bash
# Check container status
docker-compose ps

# View resource usage
docker stats

# Inspect service
docker-compose exec web env | grep ENCRYPTION_KEY
```

---

## Performance & Optimization

### Memory Usage

Expected memory when running:

| Component | RAM | Notes |
|-----------|-----|-------|
| Web Service | ~50MB | Django + dependencies |
| Worker Service | ~100MB | Task processor |
| SQLite Database | ~5-50MB | Varies with data |
| Total | ~200-250MB | Very lightweight |

### Reduce Memory Usage

Edit `docker-compose.yml`:

```yaml
# Reduce workers in container
# If needed, override via environment variable
```

Or edit `dropbox_sp_migrator/settings.py`:

```python
Q_CLUSTER = {
    'workers': 1,  # Reduce from 2
    'poll': 15000,  # Increase poll interval
}
```

Then rebuild:

```bash
docker-compose build --no-cache
docker-compose up -d
```

### Database Optimization

```bash
# Connect to shell
docker-compose exec web python manage.py shell

# Check database size
>>> import os
>>> size_mb = os.path.getsize('db.sqlite3') / (1024 * 1024)
>>> print(f"Database: {size_mb:.2f}MB")

# Clean old tasks (older than 7 days)
>>> from django_q.models import Task
>>> from datetime import timedelta
>>> from django.utils import timezone
>>> cutoff = timezone.now() - timedelta(days=7)
>>> deleted, _ = Task.objects.filter(stopped__lt=cutoff).delete()
>>> print(f"Deleted {deleted} old tasks")

# Optimize database file
>>> from django.db import connection
>>> connection.cursor().execute('VACUUM')
>>> print("Database optimized")
```

---

## Development Workflow

### 1. Make Code Changes

All files are mounted as volumes, so changes are reflected immediately:

```bash
# Edit files locally
# Changes visible in container
```

### 2. Restart If Needed

```bash
# Restart web service (after settings changes)
docker-compose restart web

# Restart worker service
docker-compose restart worker

# Restart both
docker-compose restart
```

### 3. View Results

```bash
# Check logs
docker-compose logs -f

# Test API
curl http://localhost:8000/admin/
```

---

## Troubleshooting

### Containers Won't Start

```bash
# Check logs
docker-compose logs

# Rebuild containers
docker-compose build --no-cache

# Start with verbose output
docker-compose up
```

### Port Already in Use

If port 8000 is taken:

```yaml
# In docker-compose.yml
ports:
  - "8001:8000"  # Change to 8001
```

Then restart:

```bash
docker-compose down
docker-compose up -d
```

### Worker Not Processing Tasks

1. Check worker is running:
   ```bash
   docker-compose ps
   ```

2. Check logs:
   ```bash
   docker-compose logs -f worker
   ```

3. Restart worker:
   ```bash
   docker-compose restart worker
   ```

4. Check task queue:
   ```bash
   docker-compose exec web python manage.py shell
   >>> from django_q.models import Task
   >>> Task.objects.filter(stopped__isnull=True).count()
   ```

### Database Locked

SQLite can be sensitive to concurrent writes:

1. Check if processes are stuck:
   ```bash
   docker-compose logs worker | tail -20
   ```

2. Restart worker:
   ```bash
   docker-compose restart worker
   ```

3. If persistent, increase timeout in `settings.py`:
   ```python
   DATABASES = {
       'default': {
           'OPTIONS': {
               'timeout': 30,  # Retry for 30 seconds
           }
       }
   }
   ```

### Out of Memory

1. Reduce workers in `docker-compose.yml` or `settings.py`
2. Increase poll interval
3. Clean old tasks

---

## Production Deployment

### NOT Recommended for Production

SQLite + database worker is ideal for:
- ✅ Local development
- ✅ Testing
- ✅ Demos
- ✅ Single-server deployments
- ✅ <100 concurrent users

### Upgrade for Production

For production deployments, consider:

1. **PostgreSQL + Redis**:
   ```bash
   # Create docker-compose.prod.yml with:
   # - PostgreSQL service
   # - Redis service
   # - Updated DATABASE_URL and REDIS_URL
   ```

2. **Update settings.py**:
   ```python
   # Use DATABASE_URL and REDIS_URL from environment
   import dj_database_url
   DATABASES = {
       'default': dj_database_url.config(
           default='postgresql://...',
           conn_max_age=600,
       )
   }
   ```

3. **Use production web server**:
   ```bash
   # Instead of runserver, use:
   gunicorn --workers 4 --bind 0.0.0.0:8000 dropbox_sp_migrator.wsgi
   ```

---

## Docker Commands Reference

### Build & Run

```bash
# Build images
docker-compose build

# Build without cache
docker-compose build --no-cache

# Start services
docker-compose up

# Start in background
docker-compose up -d

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### Logs & Monitoring

```bash
# View logs
docker-compose logs

# Follow logs
docker-compose logs -f

# Last N lines
docker-compose logs --tail=100

# Specific service
docker-compose logs -f web
```

### Execution

```bash
# Run command in service
docker-compose exec web python manage.py shell

# Interactive shell
docker-compose exec web bash

# Check status
docker-compose ps

# View resource usage
docker stats
```

### Cleanup

```bash
# Remove stopped containers
docker-compose rm

# Remove unused images
docker image prune

# Remove unused volumes
docker volume prune

# Full cleanup
docker-compose down -v
docker image prune -a
docker volume prune
```

---

## Files Explained

### Dockerfile

- Base image: `python:3.11-slim` (lightweight)
- Installs dependencies from `requirements.txt`
- Creates app directories
- Health check configured
- Default command: migrate + runserver

### docker-compose.yml

- **web**: Django development server
  - Port 8000 exposed
  - Code mounted as volume for live reload
  - Health check configured
  - Runs migrations on startup

- **worker**: django-q2 task processor
  - Shares SQLite database with web
  - Depends on web service being healthy
  - Processes async tasks

- **db_data volume**: Persists SQLite database
  - Survives container restarts
  - Can be backed up by copying directory

### .dockerignore

- Excludes unnecessary files from image
- Reduces image size
- Speeds up builds

---

## Backup & Restore

### Backup Database

```bash
# Copy SQLite file
cp db_data/db.sqlite3 backup/db.sqlite3.backup

# From container
docker-compose exec web cp db.sqlite3 backup/db.sqlite3.backup
```

### Restore Database

```bash
# Stop services
docker-compose down

# Restore file
cp backup/db.sqlite3.backup db_data/db.sqlite3

# Start services
docker-compose up -d
```

---

## Next Steps

1. **First Migration**: Follow [WORKFLOW.md](WORKFLOW.md)
2. **Configuration**: See [QUICKSTART.md](QUICKSTART.md)
3. **Architecture**: Read [ARCHITECTURE_ENFORCEMENT.md](ARCHITECTURE_ENFORCEMENT.md)
4. **Low-Resource Tips**: See [LOW_RESOURCE_GUIDE.md](LOW_RESOURCE_GUIDE.md)
5. **Production Setup**: See [SQLITE_DB_WORKER_CONFIG.md](SQLITE_DB_WORKER_CONFIG.md)

---

## Summary

**Docker Setup**:
- ✅ Lightweight SQLite + database worker
- ✅ Zero external dependencies (no PostgreSQL, Redis)
- ✅ ~200-250MB total memory
- ✅ Perfect for local development
- ✅ One-command startup: `docker-compose up -d`
- ✅ Data persists in `db_data/` directory
- ✅ Live code reload via volumes

**Quick Reference**:

```bash
# Start
docker-compose up -d

# View logs
docker-compose logs -f

# Create admin user
docker-compose exec web python manage.py createsuperuser

# Access at http://localhost:8000

# Stop
docker-compose down
```
