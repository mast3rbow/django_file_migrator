# Low-Resource Deployment Guide

Optimized setup for minimal resource usage.

---

## System Requirements

### Minimum
- **RAM**: 256MB
- **Disk**: 100MB
- **CPU**: Single core

### Recommended  
- **RAM**: 512MB
- **Disk**: 500MB
- **CPU**: 2 cores

---

## Technology Choices for Low Resources

### Database: SQLite ✅
```
- Single file: db.sqlite3
- No server process needed
- ~5-50MB storage
- Perfect for <1000 concurrent users
```

### Task Queue: django-q2 Database Worker ✅
```
- Tasks stored in SQLite (same database)
- No Redis needed
- 2 worker processes
- ~5 second poll interval (configurable)
- Memory: ~50-100MB per worker
```

### Web Server: Django Development Server (Dev) or Gunicorn (Prod) ✅
```
Development:
  python manage.py runserver
  ~50MB memory

Production:
  gunicorn --workers 2 --bind 0.0.0.0:8000
  ~100-150MB memory total
```

### Frontend: Semantic UI CDN ✅
```
- No build step needed
- Loaded from CDN (no storage)
- Responsive, lightweight CSS framework
```

---

## Complete Low-Resource Architecture

```
┌─────────────────────────────────────┐
│  User Browser                       │
└─────────────────────────────────────┘
           ↓ HTTP/HTTPS
┌─────────────────────────────────────┐
│  Django Web Server                  │
│  (1-2 processes, ~50-100MB)         │
└─────────────────────────────────────┘
           ↓
┌─────────────────────────────────────┐
│  Background Workers (2 processes)   │
│  (django-q, ~50-100MB each)         │
└─────────────────────────────────────┘
           ↓
┌─────────────────────────────────────┐
│  SQLite Database                    │
│  (Single file: db.sqlite3)          │
│  (~5-50MB)                          │
└─────────────────────────────────────┘
           ↓
┌─────────────────────────────────────┐
│  External APIs                      │
│  - Dropbox SDK                      │
│  - Microsoft Graph API              │
└─────────────────────────────────────┘

TOTAL MEMORY: ~200-250MB
TOTAL STORAGE: ~100-200MB
```

---

## Setup Instructions

### 1. Install Dependencies (Lightweight)

```bash
# Install only what you need
pip install -r requirements.txt

# Optional: If you want to reduce package count,
# you can remove psycopg2-binary (only needed for PostgreSQL)
```

### 2. Generate Encryption Key

```bash
python manage.py generate_encryption_key
export ENCRYPTION_KEY="<generated-key>"
```

### 3. Initialize SQLite Database

```bash
# This creates db.sqlite3 (~1MB initially)
python manage.py migrate

# Create admin user
python manage.py createsuperuser
```

### 4. Run on Low-Resource Machine

**Development** (Two terminals):
```bash
# Terminal 1: Web server (~50MB)
python manage.py runserver 0.0.0.0:8000

# Terminal 2: Background worker (~100MB)
python manage.py qcluster
```

**Production** (One systemd service per component):
```bash
# Gunicorn web server
gunicorn --workers 2 --bind 0.0.0.0:8000 dropbox_sp_migrator.wsgi

# django-q cluster (separate service)
python manage.py qcluster
```

---

## Resource Monitoring

### Check Memory Usage

**Linux/Mac**:
```bash
# Monitor while running
watch -n 1 'ps aux | grep -E "runserver|qcluster|gunicorn" | grep -v grep'
```

**Windows PowerShell**:
```powershell
Get-Process python | Select-Object ProcessName, @{Name="MemoryMB";Expression={$_.WorkingSet / 1MB}} | Format-Table
```

### Monitor Database Size

```bash
# Check SQLite file size
ls -lh db.sqlite3

# Or in Python
import os
size_mb = os.path.getsize('db.sqlite3') / (1024 * 1024)
print(f"Database size: {size_mb:.2f}MB")
```

### Check Task Queue

```bash
python manage.py shell
>>> from django_q.models import Task
>>> Task.objects.count()  # Total tasks
>>> Task.objects.filter(stopped__isnull=True).count()  # Running
>>> Task.objects.filter(success=False).count()  # Failed
```

---

## Optimization Tips

### Reduce Memory Usage

1. **Decrease worker count**:
   ```python
   Q_CLUSTER = {
       'workers': 1,  # Even more lightweight
   }
   ```

2. **Increase poll interval**:
   ```python
   Q_CLUSTER = {
       'poll': 15000,  # Check every 15 seconds instead of 5
   }
   ```

3. **Limit queue size**:
   ```python
   Q_CLUSTER = {
       'queue_limit': 50,  # Instead of 100
   }
   ```

### Reduce Disk Usage

1. **Clean old tasks**:
   ```bash
   python manage.py shell
   >>> from django_q.models import Task
   >>> from datetime import timedelta
   >>> from django.utils import timezone
   >>> cutoff = timezone.now() - timedelta(days=7)
   >>> Task.objects.filter(stopped__lt=cutoff).delete()
   ```

2. **Clear logs periodically**:
   ```bash
   # Keep only last 100 lines
   tail -100 migration.log > migration.log.tmp
   mv migration.log.tmp migration.log
   ```

3. **Use log rotation** (production):
   ```bash
   # Set up logrotate
   sudo cat > /etc/logrotate.d/django_migrator << EOF
   /path/to/migration.log {
       daily
       rotate 7
       compress
       delaycompress
       notifempty
   }
   EOF
   ```

---

## Deployment Scenarios

### Scenario 1: Small Team (5-10 users)

**Machine**: 1GB RAM, 10GB disk

```bash
# On startup
python manage.py migrate
python manage.py runserver 0.0.0.0:8000 &
python manage.py qcluster &
```

**Expected**:
- Web server: ~50MB
- Worker: ~100MB
- Database: ~20-50MB
- Total: ~170-200MB

### Scenario 2: Dedicated Server (100-500 users)

**Machine**: 2GB RAM, 50GB disk

```bash
# Create systemd services for persistence
# See: Production Deployment section below
```

### Scenario 3: Shared Hosting

**Option 1**: Use hosting that supports Django + SQLite
- Check provider supports python packages
- Ensure write access to app directory (for db.sqlite3)

**Option 2**: Use cPanel/Plesk if available
- Most support Python + SQLite
- Follow provider's Django deployment guide

---

## Production Deployment (Lightweight)

### Using Systemd (Linux)

Create `/etc/systemd/system/django-migrator-web.service`:
```ini
[Unit]
Description=Django File Migrator Web Server
After=network.target
Wants=django-migrator-worker.service

[Service]
Type=notify
User=www-data
WorkingDirectory=/path/to/django_file_migrator
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/gunicorn \
    --workers 2 \
    --worker-class sync \
    --bind 0.0.0.0:8000 \
    --timeout 60 \
    dropbox_sp_migrator.wsgi
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/django-migrator-worker.service`:
```ini
[Unit]
Description=Django File Migrator Background Worker
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/django_file_migrator
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python manage.py qcluster
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable django-migrator-web django-migrator-worker
sudo systemctl start django-migrator-web django-migrator-worker
```

### Using Supervisor (Alternative)

Create `/etc/supervisor/conf.d/django-migrator.conf`:
```ini
[program:django-migrator-web]
command=/path/to/venv/bin/gunicorn --workers 2 --bind 0.0.0.0:8000 dropbox_sp_migrator.wsgi
directory=/path/to/django_file_migrator
autostart=true
autorestart=true
startsecs=10
stopwaitsecs=10
stdout_logfile=/path/to/django_file_migrator/logs/web.log
stderr_logfile=/path/to/django_file_migrator/logs/web_err.log

[program:django-migrator-worker]
command=/path/to/venv/bin/python manage.py qcluster
directory=/path/to/django_file_migrator
autostart=true
autorestart=true
startsecs=10
stopwaitsecs=10
stdout_logfile=/path/to/django_file_migrator/logs/worker.log
stderr_logfile=/path/to/django_file_migrator/logs/worker_err.log
```

Then:
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start django-migrator-web django-migrator-worker
```

---

## Monitoring & Maintenance

### Weekly Tasks

```bash
# Check database size
ls -lh db.sqlite3

# Clean old tasks (older than 30 days)
python manage.py shell << EOF
from django_q.models import Task
from datetime import timedelta
from django.utils import timezone
cutoff = timezone.now() - timedelta(days=30)
deleted, _ = Task.objects.filter(stopped__lt=cutoff).delete()
print(f"Deleted {deleted} old tasks")
EOF

# Check for errors in logs
tail -50 migration.log | grep ERROR
```

### Monthly Tasks

```bash
# Backup database
cp db.sqlite3 backups/db.sqlite3.$(date +%Y%m%d)

# Vacuum SQLite (optimize file size)
python manage.py shell << EOF
from django.db import connection
connection.cursor().execute('VACUUM')
print("Database optimized")
EOF

# Check system resources
free -h              # Linux memory
du -sh .             # Disk usage
ps aux | grep python # Running processes
```

---

## Troubleshooting Low-Resource Issues

### Out of Memory

1. Reduce workers:
   ```python
   Q_CLUSTER = {'workers': 1}
   ```

2. Increase poll interval:
   ```python
   Q_CLUSTER = {'poll': 30000}  # 30 seconds
   ```

3. Reduce queue limit:
   ```python
   Q_CLUSTER = {'queue_limit': 25}
   ```

### Database Locked

**Cause**: Too many concurrent writes to SQLite

**Solution 1**: Reduce concurrent tasks
```python
Q_CLUSTER = {'workers': 1, 'bulk': 1}
```

**Solution 2**: Increase busy_timeout
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': 'db.sqlite3',
        'OPTIONS': {
            'timeout': 30,  # Retry for 30 seconds
        },
    }
}
```

### Slow Task Execution

1. Check if worker is running:
   ```bash
   ps aux | grep qcluster
   ```

2. Check task queue:
   ```bash
   python manage.py shell
   >>> from django_q.models import Task
   >>> Task.objects.filter(stopped__isnull=True).count()
   ```

3. Check if database is locked:
   ```bash
   fuser db.sqlite3
   ```

---

## Upgrading (When You Outgrow SQLite)

### To PostgreSQL

1. Install PostgreSQL
2. Create database
3. Update settings.py
4. Dump data: `python manage.py dumpdata > data.json`
5. Migrate: `python manage.py migrate`
6. Load data: `python manage.py loaddata data.json`

### To Redis + Cluster

1. Install Redis
2. Update `Q_CLUSTER` to use Redis
3. Increase workers
4. Restart

---

## Performance Estimates

| Metric | Single File | 1000 Files | 10000 Files |
|--------|------------|-----------|------------|
| Index Time | <1s | 20-60s | 3-10 min |
| Migration (avg 1MB) | ~5-10s | 1-3 min | 10-30 min |
| Database Size | ~1MB | ~10MB | ~50MB |
| Memory Used | ~150MB | ~200MB | ~250MB |

---

## Summary

**SQLite + Database Worker** provides:
- ✅ Minimal resource usage (~200-250MB RAM, ~100MB disk)
- ✅ Zero external dependencies (no Redis, no extra server)
- ✅ Perfect for learning and small deployments
- ✅ Easy to backup (just copy db.sqlite3)
- ✅ Good for teams <10 people
- ✅ Suitable for <100 concurrent users

**When to upgrade**:
- ❌ >1000 concurrent users
- ❌ >10,000 migrations/day
- ❌ Need high availability
- ❌ Multiple servers needed

---

For setup, see [QUICKSTART.md](QUICKSTART.md)
For detailed django-q2 config, see [SQLITE_DB_WORKER_CONFIG.md](SQLITE_DB_WORKER_CONFIG.md)
