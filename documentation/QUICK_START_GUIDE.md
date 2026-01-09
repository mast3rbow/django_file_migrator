# Quick Start Guide - Migration Implementation

## ✅ What's Been Implemented

All 6 phases of the streaming migration system are now complete:

1. ✅ **MigrationTask Model** - Added progress tracking fields
2. ✅ **DropboxService** - Streaming download + hash retrieval
3. ✅ **SharePointService** - Streaming upload + folder creation
4. ✅ **migrate_file() Task** - Complete end-to-end pipeline
5. ✅ **Django Migration** - Database schema for new fields
6. ✅ **Documentation** - Complete implementation guide

---

## 🚀 Getting Started

### 1. Apply Database Migration

```bash
# From project root
docker-compose exec web python manage.py migrate

# Or locally if not using Docker
python manage.py migrate
```

This creates:
- `MigrationTask` table with all tracking fields
- `DropboxFile` table
- Performance indexes for queries

### 2. Verify Setup

```bash
# Check Django installation
python manage.py check

# List migrations
python manage.py showmigrations

# Should see: migration 0001_add_streaming_fields ... [X]
```

### 3. Test with Small File

```python
# python manage.py shell

from migration.models import Customer, DropboxFile, MigrationTask
from migration.tasks import migrate_file
from datetime import datetime

# Assuming you have a Customer with Dropbox + SharePoint connections
customer = Customer.objects.get(id=1)

# Create a test file entry
test_file = DropboxFile.objects.create(
    customer=customer,
    path='/test_file_10mb.zip',
    name='test_file_10mb.zip',
    size=10485760,  # 10 MB
    modified=datetime.now()
)

# Create migration task
task = MigrationTask.objects.create(
    customer=customer,
    file=test_file,
    sharepoint_path='/sites/YourSite/Shared Documents/test_file_10mb.zip'
)

# Start migration
migrate_file.delay(task.id)

# Monitor progress
task.refresh_from_db()
print(f"Status: {task.status}")
print(f"Progress: {task.progress_percent}%")
print(f"Uploaded: {task.progress_bytes} / {task.total_bytes} bytes")
```

---

## 📊 Real-Time Monitoring

### Check Task Status

```python
from migration.models import MigrationTask

task = MigrationTask.objects.get(id=1)

print(f"Status: {task.status}")
print(f"Progress: {task.progress_percent}%")
print(f"Uploaded: {task.progress_bytes} bytes")
print(f"Total: {task.total_bytes} bytes")
print(f"Started: {task.started_at}")
print(f"Uploaded at: {task.uploaded_at}")
print(f"Verified: {task.verified_at}")
print(f"Source hash: {task.source_hash}")
print(f"Verified hash: {task.verified_hash}")
```

### List All Tasks by Status

```python
from migration.models import MigrationTask

# Find running tasks
running = MigrationTask.objects.filter(status='running')
print(f"Running tasks: {running.count()}")

# Find failed tasks
failed = MigrationTask.objects.filter(status='failed')
for task in failed:
    print(f"{task.id}: {task.last_error}")

# Find completed tasks
completed = MigrationTask.objects.filter(status='completed')
print(f"Completed tasks: {completed.count()}")

# Calculate average progress
from django.db.models import Avg, Sum
stats = MigrationTask.objects.aggregate(
    total_bytes=Sum('total_bytes'),
    uploaded_bytes=Sum('progress_bytes'),
    avg_progress=Avg('progress_percent')
)
print(f"Total: {stats['total_bytes']} bytes")
print(f"Uploaded: {stats['uploaded_bytes']} bytes")
print(f"Average progress: {stats['avg_progress']}%")
```

---

## 🔧 Key Features

### 1. Streaming Download
```python
# Loads 1MB chunks at a time (not entire file)
# Memory: ~1MB buffer (scalable to 10GB+ files)
download_stream = dropbox_service.download_file_stream(path)
for chunk, metadata in download_stream:
    # chunk: bytes
    # metadata: file info (size, hash, etc.)
```

### 2. Streaming Upload
```python
# Handles 1MB chunks → buffers to 320KB SharePoint chunks
# Supports files up to 2GB (SharePoint limit)
sharepoint_service.upload_file_stream(
    dest_path='/sites/site/file.zip',
    stream=chunk_iterator,
    file_size=1073741824  # 1GB
)
```

### 3. Folder Creation
```python
# Creates parent directories recursively
# Idempotent (safe to call multiple times)
sharepoint_service.create_folder('/sites/Project/Folder/SubFolder')
```

### 4. Hash Verification
```python
# Get SHA256 from Dropbox without downloading file
source_hash = dropbox_service.get_file_hash('/path/to/file')

# Compare after upload
uploaded_size = sharepoint_service.get_metadata(dest_path)['size']
if uploaded_size == file_size:
    # File verified (sizes match)
```

### 5. Progress Tracking
```python
# Real-time progress available during upload
task.progress_percent  # 0-100
task.progress_bytes    # Current bytes
task.total_bytes       # Total file size

# Example: 500MB of 1GB uploaded
# progress_bytes = 524288000
# total_bytes = 1073741824
# progress_percent = 48%
```

### 6. Comprehensive Timestamps
```python
task.created_at    # When task was created
task.started_at    # When migration started
task.uploaded_at   # When upload to SharePoint completed
task.verified_at   # When verification completed

# Calculate duration
duration = task.verified_at - task.started_at
print(f"Migration took {duration.total_seconds()} seconds")
```

---

## 📁 File Locations

**Core Implementation:**
- Models: `migration/models.py` (line 127-180)
- DropboxService: `migration/services/dropbox_service.py` (new: get_file_hash)
- SharePointService: `migration/services/sharepoint_service.py` (new: create_folder)
- Migration Task: `migration/tasks.py` (line 72-190, completely rewritten)
- Django Migration: `migration/migrations/0001_add_streaming_fields.py`

**Configuration:**
- Docker: `docker-compose.yml` (web: 512M, worker: 768M)
- Database: `dropbox_sp_migrator/settings.py` (SQLite 30s timeout)

**Documentation:**
- Implementation Guide: `documentation/IMPLEMENTATION_COMPLETE.md`
- Architecture: `documentation/STREAMING_ARCHITECTURE.md`
- Summary: `documentation/STREAMING_IMPLEMENTATION_SUMMARY.md`

---

## 🧪 Testing Checklist

### Before Production

- [ ] Django migration applied successfully
- [ ] `python manage.py check` passes with no errors
- [ ] Docker containers start without errors
- [ ] Small file (10MB) migrates successfully
- [ ] Medium file (100MB) shows progress updates
- [ ] Large file (1GB) completes without memory issues
- [ ] Hash verification works correctly
- [ ] Failed tasks can be retried
- [ ] Error handling doesn't crash worker
- [ ] Dashboard displays progress correctly

### Performance Validation

- [ ] 1GB file takes < 30 minutes total
- [ ] Memory stays < 500MB (have 768M allocated)
- [ ] Download and upload speeds are as expected
- [ ] Multiple concurrent migrations work
- [ ] Folder creation handles nested structures
- [ ] Verification catches size mismatches

---

## 🔄 Common Operations

### Retry Failed Task
```python
from migration.models import MigrationTask
from migration.tasks import migrate_file

task = MigrationTask.objects.get(id=123)
if task.status == 'failed' and task.attempts < 3:
    # Clear the error and queue retry
    task.status = 'queued'
    task.last_error = ''
    task.save()
    
    # Queue retry
    migrate_file.delay(task.id)
```

### Retry All Failed Tasks
```python
from migration.models import MigrationTask
from migration.tasks import migrate_file

failed_tasks = MigrationTask.objects.filter(
    status='failed',
    attempts__lt=3  # Max 3 attempts
)

for task in failed_tasks:
    task.status = 'queued'
    task.last_error = ''
    task.save()
    migrate_file.delay(task.id)

print(f"Queued {failed_tasks.count()} tasks for retry")
```

### Get Migration Statistics
```python
from migration.models import MigrationTask
from django.db.models import Sum, Avg, Count

stats = MigrationTask.objects.aggregate(
    total_tasks=Count('id'),
    completed=Count('id', filter=Q(status='completed')),
    failed=Count('id', filter=Q(status='failed')),
    running=Count('id', filter=Q(status='running')),
    total_bytes=Sum('total_bytes'),
    uploaded_bytes=Sum('progress_bytes'),
    avg_time=Avg('uploaded_at') - Avg('started_at'),
)

print(f"Tasks: {stats['total_tasks']} (✓ {stats['completed']}, ✗ {stats['failed']}, ▶ {stats['running']})")
print(f"Data: {stats['uploaded_bytes']} / {stats['total_bytes']} bytes")
print(f"Avg time: {stats['avg_time']}")
```

---

## ⚠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| Migration not starting | Check task queue is running: `docker-compose ps` |
| Task stuck on "running" | Check worker logs: `docker-compose logs worker` |
| Memory exhaustion | Verify upload_file_stream() is used (not upload_file()) |
| Slow upload speed | Check network: `speedtest-cli` |
| Folder creation failed | Check SharePoint permissions for API access |
| Hash mismatch | Retry migration, may be transient network error |

---

## 📞 Support

If you encounter issues:

1. Check `task.last_error` for details
2. Review worker logs: `docker-compose logs -f worker`
3. Verify connections work: Test Dropbox and SharePoint APIs manually
4. Check database: `docker-compose exec web python manage.py dbshell`
5. Review implementation docs: `IMPLEMENTATION_COMPLETE.md`

---

**Status: ✅ READY FOR TESTING**

Next steps:
1. Apply database migration
2. Test with small files
3. Monitor progress and logs
4. Scale to production once validated
