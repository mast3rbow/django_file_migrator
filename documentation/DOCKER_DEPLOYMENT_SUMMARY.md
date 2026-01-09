# Docker Deployment Summary

Complete Docker setup for Django File Migrator with SQLite + database worker.

---

## Files Created/Updated

### Docker Configuration

| File | Purpose |
|------|---------|
| `Dockerfile` | Container image definition (Python 3.11-slim) |
| `docker-compose.yml` | Two-service setup (web + worker) with SQLite |
| `.dockerignore` | Exclude unnecessary files from image |

### Startup Scripts

| File | Purpose | OS |
|------|---------|-----|
| `docker-start.ps1` | Interactive startup with checks | Windows PowerShell |
| `docker-start.sh` | Interactive startup with checks | Linux/Mac |

### Documentation

| File | Purpose |
|------|---------|
| `DOCKER_DEPLOYMENT.md` | Complete Docker setup & operations guide |
| `DOCKER_ENV_SETUP.md` | Quick encryption key setup |
| `requirements-docker.txt` | Minimal dependencies for Docker |

---

## Quick Start (5 Minutes)

### Windows PowerShell

```bash
# 1. Run startup script
.\docker-start.ps1

# 2. Create admin user when prompted
docker-compose exec web python manage.py createsuperuser

# 3. Access at http://localhost:8000/admin/
```

### Linux/Mac

```bash
# 1. Run startup script
chmod +x docker-start.sh
./docker-start.sh

# 2. Create admin user
docker-compose exec web python manage.py createsuperuser

# 3. Access at http://localhost:8000/admin/
```

### Manual

```bash
# 1. Build images
docker-compose build

# 2. Start services
docker-compose up -d

# 3. Create admin user
docker-compose exec web python manage.py createsuperuser

# 4. Open browser to http://localhost:8000/admin/
```

---

## Architecture

```
Docker Host Machine (Your Computer)
├── Web Service (Port 8000)
│   ├── Django 4.2.8
│   ├── ~50MB RAM
│   └── Runs migrations on startup
│
├── Worker Service
│   ├── django-q2 database worker
│   ├── 2 background processes
│   └── ~100MB RAM
│
└── Shared Storage
    ├── SQLite Database (db_data/db.sqlite3)
    ├── ~5-50MB storage
    └── Persists across restarts
```

---

## Key Configuration

### Services

**Web**:
- Command: `python manage.py migrate && python manage.py runserver 0.0.0.0:8000`
- Port: 8000
- Memory: ~50MB
- Runs migrations automatically on startup
- Mounts code for live reload

**Worker**:
- Command: `python manage.py qcluster`
- Background tasks every 5 seconds
- Memory: ~100MB
- Shares SQLite database with web service
- Depends on web service being healthy

### Database

- Type: SQLite (file-based)
- Location: `db_data/db.sqlite3`
- Size: ~5-50MB (grows with usage)
- Persists in Docker volume
- Zero external dependencies

### Environment

Set in `docker-compose.yml`:

```yaml
ENCRYPTION_KEY: "fernet_key=..."  # IMPORTANT: Set this!
DEBUG: "True"                      # Development mode
SECRET_KEY: "dev-secret-..."       # Django secret
ALLOWED_HOSTS: "localhost,..."     # Allowed domains
```

---

## Common Operations

### Start/Stop

```bash
# Start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down

# Stop and clean (WARNING: deletes database)
docker-compose down -v
```

### Admin Tasks

```bash
# Create admin user
docker-compose exec web python manage.py createsuperuser

# Run custom command
docker-compose exec web python manage.py <command>

# Django shell
docker-compose exec web python manage.py shell

# SQLite shell
docker-compose exec web sqlite3 db.sqlite3
```

### Monitoring

```bash
# Check status
docker-compose ps

# View logs (all)
docker-compose logs -f

# View logs (web only)
docker-compose logs -f web

# View logs (worker only)
docker-compose logs -f worker

# Resource usage
docker stats
```

### Database

```bash
# Check tasks
docker-compose exec web python manage.py shell
>>> from django_q.models import Task
>>> Task.objects.count()
>>> Task.objects.filter(success=False).count()

# Clean old tasks
>>> from datetime import timedelta
>>> from django.utils import timezone
>>> cutoff = timezone.now() - timedelta(days=7)
>>> Task.objects.filter(stopped__lt=cutoff).delete()

# Check database size
>>> import os
>>> os.path.getsize('db.sqlite3') / 1024 / 1024
```

---

## Performance Characteristics

### Memory Usage

| Component | RAM |
|-----------|-----|
| Web service | ~50MB |
| Worker service | ~100MB |
| SQLite overhead | <10MB |
| **Total** | **~200-250MB** |

### Disk Usage

| Component | Storage |
|-----------|---------|
| Docker image | ~600MB |
| Database file | ~5-50MB |
| Logs | <10MB |
| **Total** | **~650MB** |

### Performance

| Operation | Time |
|-----------|------|
| Container startup | 5-10s |
| Migration (1000 files) | 1-3 min |
| Database backup | <1s |
| Task processing | 1-10/sec |

---

## Security Considerations

### Development (Current Setup)

✅ Perfect for:
- Local development
- Team demos
- Testing
- Learning

⚠️ Issues:
- `DEBUG=True` (verbose errors)
- Weak `SECRET_KEY`
- No HTTPS
- Credentials logged to console

### Production Upgrade

To secure for production:

1. **Change Environment Variables**:
   ```yaml
   DEBUG: "False"
   SECRET_KEY: "<strong-random-key>"
   ENCRYPTION_KEY: "<generated-fernet-key>"
   ALLOWED_HOSTS: "yourdomain.com"
   ```

2. **Use HTTPS**:
   ```yaml
   # Behind reverse proxy or with SSL cert
   SECURE_SSL_REDIRECT: "True"
   SESSION_COOKIE_SECURE: "True"
   CSRF_COOKIE_SECURE: "True"
   ```

3. **Database**:
   ```yaml
   # Upgrade to PostgreSQL + persistent connection
   DATABASE_URL: "postgresql://..."
   ```

4. **Task Queue**:
   ```yaml
   # Upgrade to Redis + cluster for high volume
   REDIS_URL: "redis://..."
   ```

---

## Troubleshooting

### Port 8000 Already in Use

```yaml
# In docker-compose.yml, change port mapping
ports:
  - "8001:8000"  # Use 8001 instead

# Then access at http://localhost:8001
```

### Services Won't Start

```bash
# Check Docker is running
docker --version

# Check logs
docker-compose logs

# Rebuild
docker-compose build --no-cache

# Start again
docker-compose up -d
```

### Worker Not Processing Tasks

```bash
# Check worker is running
docker-compose ps

# Restart worker
docker-compose restart worker

# Check logs
docker-compose logs -f worker

# Verify tasks exist
docker-compose exec web python manage.py shell
>>> from django_q.models import Task
>>> Task.objects.count()
```

### Database Locked

SQLite is sensitive to concurrent writes:

```bash
# Restart services
docker-compose restart

# If persistent, reduce workers in settings.py:
Q_CLUSTER = {
    'workers': 1,  # Reduce from 2
}

# Then rebuild
docker-compose build
docker-compose up -d
```

### Out of Memory

```bash
# Reduce workers and increase poll interval in settings.py:
Q_CLUSTER = {
    'workers': 1,
    'poll': 15000,  # 15 seconds instead of 5
}

# Rebuild
docker-compose build --no-cache
docker-compose up -d
```

---

## Upgrade Path (When You Outgrow SQLite)

### To PostgreSQL + Redis

1. Create `docker-compose.prod.yml` with PostgreSQL and Redis services
2. Update `settings.py` to use DATABASE_URL and REDIS_URL environment variables
3. Update Q_CLUSTER configuration for Redis
4. Run: `docker-compose -f docker-compose.prod.yml up -d`

### To Kubernetes

1. Create Dockerfile (already done)
2. Build and push image to container registry
3. Create Kubernetes deployment manifests
4. Deploy with: `kubectl apply -f k8s/`

---

## Next Steps

1. **Setup**: Follow DOCKER_ENV_SETUP.md for encryption key setup
2. **Start**: Run `docker-compose up -d` or use startup script
3. **Admin**: Create superuser and login
4. **Configure**: Add Dropbox and SharePoint connections
5. **Migrate**: Follow WORKFLOW.md for first migration

---

## File Reference

### Configuration Files

- `Dockerfile`: Container build instructions
- `docker-compose.yml`: Services definition
- `.dockerignore`: Excluded files from image
- `requirements-docker.txt`: Minimal pip dependencies
- `requirements.txt`: Full dependencies (with optional PostgreSQL/Redis)

### Startup Scripts

- `docker-start.ps1`: PowerShell startup (Windows)
- `docker-start.sh`: Bash startup (Linux/Mac)

### Documentation

- `DOCKER_DEPLOYMENT.md`: Comprehensive operations guide
- `DOCKER_ENV_SETUP.md`: Quick encryption setup
- `DOCKER_DEPLOYMENT_SUMMARY.md`: This file

### Application

- `manage.py`: Django management tool
- `dropbox_sp_migrator/settings.py`: Django settings
- `migration/`: Django app code
- `db_data/`: Persistent SQLite volume

---

## Summary

**Docker Setup Provides**:
- ✅ Lightweight container (Python 3.11-slim)
- ✅ SQLite database (no external DB)
- ✅ Database worker (no Redis)
- ✅ Automatic migrations on startup
- ✅ Live code reload via volumes
- ✅ Persistent data in db_data/ directory
- ✅ ~200-250MB total memory
- ✅ Perfect for local development

**Quick Reference**:

```bash
# Start
docker-compose up -d

# Create admin
docker-compose exec web python manage.py createsuperuser

# Access
http://localhost:8000/admin/

# Logs
docker-compose logs -f

# Stop
docker-compose down
```

---

**Ready to deploy? Start with DOCKER_ENV_SETUP.md**
