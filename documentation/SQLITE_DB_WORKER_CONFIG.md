# SQLite + Database Worker Configuration

## Lightweight Setup for Low-Resource Environments

This document explains the optimized SQLite + django-q2 database worker configuration.

---

## Why This Setup?

### Benefits
- ✅ **No external dependencies** - SQLite included with Django
- ✅ **Minimal memory overhead** - ~20-50MB vs cluster mode
- ✅ **File-based storage** - Single db.sqlite3 file
- ✅ **Database worker** - Tasks stored in same database
- ✅ **Perfect for** - Development, demos, low-traffic deployments
- ✅ **Easy debugging** - All data in one place

### Trade-offs
- ❌ Single process (not truly concurrent)
- ❌ Limited to ~50 concurrent requests
- ❌ Not ideal for high-traffic production (1000+ req/day)

---

## Configuration Details

### Database (SQLite)
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(BASE_DIR, 'db.sqlite3'),
    }
}
```

**File location**: `project_root/db.sqlite3`

**Size**: ~1-10MB (grows with data)

### Django-Q2 Worker (Database-Backed)
```python
Q_CLUSTER = {
    'name': 'migration',
    'workers': 2,                    # Reduced for low resources
    'timeout': 600,                  # Task timeout (10 minutes)
    'retry': 120,                    # Retry delay (2 minutes)
    'queue_limit': 100,              # Max queued tasks
    'bulk': 5,                       # Batch process size
    'orm': 'default',                # Use Django ORM (SQLite)
    'catch_up': False,               # Don't catch up on restart
    'poll': 5000,                    # Poll interval (5 seconds)
}
```

**Key Points**:
- `'orm': 'default'` - Tasks stored in database (not Redis/cluster)
- `'workers': 2` - 2 background workers (adjustable)
- `'poll': 5000` - Check for tasks every 5 seconds

---

## Task Storage

### Where Tasks Are Stored
```
Database: db.sqlite3
Table: django_q_task
├── id (primary key)
├── name (task function name)
├── func (function path, e.g., 'migration.tasks.migrate_file')
├── args (serialized arguments)
├── kwargs (serialized keyword arguments)
├── result (serialized result)
├── started (timestamp)
├── stopped (timestamp)
├── success (boolean)
└── attempt_count (retry counter)
```

### Query Example
```python
from django_q.models import Task

# See all tasks
Task.objects.all()

# See failed tasks
Task.objects.filter(success=False)

# See running tasks
Task.objects.filter(stopped__isnull=True)

# See completed today
from django.utils import timezone
from datetime import timedelta

today = timezone.now() - timedelta(days=1)
Task.objects.filter(stopped__gte=today, success=True)
```

---

## Performance Characteristics

### Throughput
- **File indexing**: ~100-500 files/second (Dropbox API limited)
- **Migration**: ~1-10 files/second (file size dependent)
- **Concurrent tasks**: Up to 2 (configurable, default 2)
- **Queue capacity**: 100 tasks max (configurable)

### Latency
- **Task pickup**: 0-5 seconds (poll interval)
- **Task execution**: Immediate once picked up
- **Memory per task**: ~1-10MB (depends on file size)

### Resource Usage
- **Disk space**: ~5-50MB for database
- **Memory**: ~80-150MB total (Django + 2 workers)
- **CPU**: ~5-20% during migration (varies)

---

## Running the Application

### Start Services
```bash
# Terminal 1: Django dev server
python manage.py runserver

# Terminal 2: Background worker
python manage.py qcluster
```

### Monitor Task Queue
```bash
# View task queue (in Django shell)
python manage.py shell
>>> from django_q.models import Task
>>> Task.objects.filter(success=False).count()  # Failed tasks
>>> Task.objects.filter(stopped__isnull=True).count()  # Running
```

### Check Admin
```
http://localhost:8000/admin/django_q/task/
```

View all tasks with status, timestamps, and results.

---

## Production Considerations

### When This Setup Works
- ✅ Development and testing
- ✅ Demos and proof-of-concepts
- ✅ Small teams (<5 users)
- ✅ Low volume (<100 migrations/day)
- ✅ Single server deployments

### When to Upgrade
- ❌ High volume (>1000 migrations/day)
- ❌ Multiple servers
- ❌ Need true concurrency
- ❌ 24/7 uptime requirements

### Upgrade Path
1. **Redis + Cluster**: Install Redis, update `Q_CLUSTER`
2. **PostgreSQL**: Better than SQLite for production
3. **Kubernetes**: Horizontal scaling with multiple workers

---

## Configuration Tuning

### Increase Workers (for more parallelism)
```python
Q_CLUSTER = {
    'workers': 4,  # Instead of 2
    # ... rest of config
}
```

**Trade-off**: More memory usage (~50MB per worker)

### Decrease Poll Interval (for faster task pickup)
```python
Q_CLUSTER = {
    'poll': 1000,  # Instead of 5000 (1 second instead of 5)
    # ... rest of config
}
```

**Trade-off**: Higher CPU usage, more database queries

### Increase Task Timeout
```python
Q_CLUSTER = {
    'timeout': 1200,  # Instead of 600 (20 minutes instead of 10)
    # ... rest of config
}
```

**Use case**: For very large files or slow networks

---

## Troubleshooting

### Tasks Not Running?

1. Check worker is running:
   ```bash
   python manage.py qcluster
   ```

2. Check tasks in queue:
   ```bash
   python manage.py shell
   >>> from django_q.models import Task
   >>> Task.objects.filter(stopped__isnull=True).count()
   ```

3. Check recent failures:
   ```bash
   >>> Task.objects.filter(success=False).order_by('-stopped')[:5]
   ```

### Database Locked?

This can happen with many concurrent tasks:

1. Restart worker:
   ```bash
   # Stop qcluster (Ctrl+C)
   # Reduce workers in settings.py (e.g., 2 instead of 4)
   # Restart qcluster
   python manage.py qcluster
   ```

2. Or increase poll interval:
   ```python
   Q_CLUSTER = {
       'poll': 10000,  # 10 seconds instead of 5
   }
   ```

### Memory Growing?

If memory usage keeps increasing:

1. Reduce workers:
   ```python
   Q_CLUSTER = {
       'workers': 1,  # Minimum
   }
   ```

2. Or upgrade to Redis (external task queue)

---

## Environment Variables

Configure behavior via environment variables:

```bash
# Worker settings
export Q_WORKERS=2              # Number of workers (default: 2)
export Q_TIMEOUT=600            # Task timeout in seconds (default: 600)
export Q_POLL=5000              # Poll interval in ms (default: 5000)
export Q_QUEUE_LIMIT=100        # Max queued tasks (default: 100)
export Q_BULK=5                 # Batch size (default: 5)

# Django settings
export DEBUG=True
export SECRET_KEY=your-key-here
export ENCRYPTION_KEY=your-encryption-key
```

### Example Production Setup
```bash
export Q_WORKERS=2
export Q_TIMEOUT=1200           # 20 min timeout
export Q_POLL=10000             # 10 sec poll (less CPU)
export Q_QUEUE_LIMIT=50         # Lower limit
export DEBUG=False
```

---

## Database Management

### Backup Database
```bash
# Copy the file
cp db.sqlite3 db.sqlite3.backup

# Or use Django management command
python manage.py dumpdata > backup.json
```

### Clear Old Tasks
```bash
python manage.py shell
>>> from django_q.models import Task
>>> from django.utils import timezone
>>> from datetime import timedelta
>>>
>>> # Delete tasks older than 30 days
>>> cutoff = timezone.now() - timedelta(days=30)
>>> Task.objects.filter(stopped__lt=cutoff).delete()
```

### Optimize Database
```bash
python manage.py shell
>>> from django.db import connection
>>> connection.cursor().execute('VACUUM')
```

---

## Summary

**SQLite + Database Worker** is perfect for:
- ✅ Getting started quickly
- ✅ Development and testing
- ✅ Small deployments
- ✅ Learning the system

**Configuration**:
- Database: `db.sqlite3` (automatic)
- Workers: 2 (configurable)
- Poll interval: 5 seconds (configurable)
- Memory: ~100-150MB
- Storage: ~5-50MB

**When to upgrade**: >100 concurrent users or >1000 migrations/day

---

See [QUICKSTART.md](QUICKSTART.md) for setup instructions.
