# Streaming Implementation Testing Guide

## Quick Start Testing

### Prerequisites

```bash
# Ensure Docker is running
docker --version

# Ensure workspace has streaming implementation
# Files modified:
# - migration/services/dropbox_service.py (added download_file_stream)
# - migration/services/sharepoint_service.py (added upload_file_stream)
# - migration/tasks.py (updated migrate_file)
# - settings.py (timeout: 600 → 3600)
# - docker-compose.yml (worker memory: 512M)
```

---

## Test 1: Unit Test for Streaming Download

### Objective
Verify `download_file_stream()` yields chunks correctly

### Code

Create file: `migration/tests/test_streaming_download.py`

```python
"""Test streaming download functionality."""
from unittest.mock import Mock, patch, MagicMock
from migration.services.dropbox_service import DropboxService
import pytest


def test_download_file_stream_yields_chunks():
    """Test that download_file_stream yields chunks correctly."""
    # Mock Dropbox connection
    mock_connection = Mock()
    mock_connection.access_token = "test-token"
    
    # Mock Dropbox client
    mock_client = MagicMock()
    
    # Mock metadata
    mock_metadata = Mock()
    mock_metadata.size = 5242880  # 5MB
    
    # Mock response with iter_content
    mock_response = Mock()
    chunk_data = b'x' * 1024 * 1024  # 1MB chunk
    mock_response.iter_content.return_value = [chunk_data] * 5  # 5 chunks = 5MB
    
    mock_client.files_download.return_value = (mock_metadata, mock_response)
    
    # Create service
    service = DropboxService(mock_connection)
    service.client = mock_client
    
    # Test stream
    chunks = list(service.download_file_stream('/test.bin', chunk_size=1024*1024))
    
    # Verify
    assert len(chunks) == 5, f"Expected 5 chunks, got {len(chunks)}"
    
    # First chunk has metadata
    first_chunk, first_metadata = chunks[0]
    assert first_metadata is not None, "First chunk should have metadata"
    assert first_metadata.size == 5242880, "Metadata should have correct size"
    
    # Remaining chunks don't have metadata
    for chunk, metadata in chunks[1:]:
        assert metadata is None, "Subsequent chunks should not have metadata"
        assert chunk == chunk_data, "Chunk data should match"
    
    print("✅ Test 1 PASSED: download_file_stream yields chunks correctly")


def test_download_file_stream_large_file():
    """Test streaming with 1GB file simulation."""
    mock_connection = Mock()
    mock_connection.access_token = "test-token"
    mock_client = MagicMock()
    
    # 1GB file metadata
    mock_metadata = Mock()
    mock_metadata.size = 1024 * 1024 * 1024  # 1GB
    
    # Generate 1MB chunks
    chunk_data = b'x' * (1024 * 1024)
    chunk_count = 1024  # 1024 * 1MB = 1GB
    mock_response = Mock()
    mock_response.iter_content.return_value = [chunk_data] * chunk_count
    
    mock_client.files_download.return_value = (mock_metadata, mock_response)
    
    service = DropboxService(mock_connection)
    service.client = mock_client
    
    # Count chunks
    chunk_counter = 0
    total_bytes = 0
    for chunk, metadata in service.download_file_stream('/large.bin', chunk_size=1024*1024):
        chunk_counter += 1
        total_bytes += len(chunk)
    
    assert chunk_counter == 1024, f"Expected 1024 chunks, got {chunk_counter}"
    assert total_bytes == 1024 * 1024 * 1024, f"Expected 1GB total, got {total_bytes} bytes"
    
    print(f"✅ Test 1B PASSED: 1GB file streamed in {chunk_counter} chunks ({total_bytes} bytes)")
```

### Run Test

```bash
cd /path/to/django_file_migrator

# Run unit test
python -m pytest migration/tests/test_streaming_download.py -v

# Expected output:
# test_streaming_download.py::test_download_file_stream_yields_chunks PASSED
# test_streaming_download.py::test_download_file_stream_large_file PASSED
```

---

## Test 2: Unit Test for Streaming Upload

### Objective
Verify `upload_file_stream()` buffers and uploads chunks correctly

### Code

Create file: `migration/tests/test_streaming_upload.py`

```python
"""Test streaming upload functionality."""
from unittest.mock import Mock, patch, MagicMock, call
from migration.services.sharepoint_service import SharePointService
import pytest


def test_upload_file_stream_large_file():
    """Test that upload_file_stream buffers and uploads correctly."""
    # Mock SharePoint connection
    mock_connection = Mock()
    mock_connection.tenant_id = "tenant-id"
    mock_connection.client_id = "client-id"
    mock_connection.client_secret = "secret"
    
    service = SharePointService(mock_connection, site_id='site-id')
    
    # Mock methods
    with patch.object(service, '_get_access_token', return_value='test-token'):
        with patch.object(service, '_create_upload_session', return_value='upload-url'):
            with patch.object(service, '_upload_chunk') as mock_upload_chunk:
                service.access_token = 'test-token'
                
                # Generate stream: 10 chunks of 100KB each = 1MB total
                def chunk_stream():
                    for i in range(10):
                        yield b'x' * 100 * 1024  # 100KB chunk
                
                # Test streaming upload (1MB file, 320KB chunks per upload)
                result = service.upload_file_stream(
                    '/test.bin',
                    chunk_stream(),
                    1024 * 1024  # 1MB total
                )
                
                # Verify upload_chunk was called ~4 times (1MB / 320KB ≈ 3-4 chunks)
                assert mock_upload_chunk.call_count >= 3, \
                    f"Expected at least 3 chunk uploads, got {mock_upload_chunk.call_count}"
                
                print(f"✅ Test 2 PASSED: Uploaded 1MB in {mock_upload_chunk.call_count} SharePoint chunks")


def test_upload_file_stream_buffer_alignment():
    """Test that chunks are properly aligned to 320KB SharePoint limit."""
    mock_connection = Mock()
    service = SharePointService(mock_connection, site_id='site-id')
    
    with patch.object(service, '_get_access_token', return_value='token'):
        with patch.object(service, '_create_upload_session', return_value='url'):
            with patch.object(service, '_upload_chunk') as mock_chunk:
                service.access_token = 'token'
                
                # Generate stream of exact 320KB chunks (SharePoint alignment)
                def aligned_stream():
                    chunk_size = 320 * 1024
                    for i in range(3):
                        yield b'x' * chunk_size
                
                # 3 x 320KB = 960KB
                result = service.upload_file_stream(
                    '/aligned.bin',
                    aligned_stream(),
                    960 * 1024
                )
                
                # Should have exactly 3 uploads (perfectly aligned)
                assert mock_chunk.call_count == 3, \
                    f"Expected 3 uploads (perfect alignment), got {mock_chunk.call_count}"
                
                print("✅ Test 2B PASSED: Chunks properly aligned to 320KB SharePoint limit")
```

### Run Test

```bash
python -m pytest migration/tests/test_streaming_upload.py -v

# Expected output:
# test_streaming_upload.py::test_upload_file_stream_large_file PASSED
# test_streaming_upload.py::test_upload_file_stream_buffer_alignment PASSED
```

---

## Test 3: Integration Test - Streaming Pipeline

### Objective
Test the complete streaming pipeline: download → pipe → upload

### Code

Create file: `migration/tests/test_streaming_pipeline.py`

```python
"""Test end-to-end streaming pipeline."""
from unittest.mock import Mock, patch
from migration.services.dropbox_service import DropboxService
from migration.services.sharepoint_service import SharePointService
from migration.tasks import migrate_file
from migration.models import Customer, MigrationTask, DropboxFile
import pytest
from django.test import TestCase


class StreamingPipelineTest(TestCase):
    """Test streaming pipeline end-to-end."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create test customer
        self.customer = Customer.objects.create(
            name='Test Customer',
            email='test@example.com'
        )
        
        # Create test file
        self.file = DropboxFile.objects.create(
            customer=self.customer,
            path='/test/document.pdf',
            is_folder=False,
            size=10 * 1024 * 1024,  # 10MB
            dropbox_id='id-123'
        )
        
        # Create migration task
        self.task = MigrationTask.objects.create(
            customer=self.customer,
            file=self.file,
            sharepoint_path='/Shared Documents/document.pdf',
            status='pending'
        )
    
    @patch('migration.tasks.DropboxService')
    @patch('migration.tasks.SharePointService')
    def test_streaming_pipeline(self, mock_sp_service, mock_db_service):
        """Test that migrate_file uses streaming methods."""
        
        # Mock Dropbox service
        mock_dropbox = Mock()
        mock_db_service.return_value = mock_dropbox
        
        # Mock metadata
        mock_metadata = Mock()
        mock_metadata.size = 10 * 1024 * 1024  # 10MB
        mock_dropbox.get_file_metadata.return_value = mock_metadata
        
        # Mock streaming download
        def mock_stream():
            chunk = b'x' * (1024 * 1024)  # 1MB chunks
            for i in range(10):
                yield chunk, mock_metadata if i == 0 else None
        
        mock_dropbox.download_file_stream.return_value = mock_stream()
        
        # Mock SharePoint service
        mock_sharepoint = Mock()
        mock_sp_service.return_value = mock_sharepoint
        mock_sharepoint.upload_file_stream.return_value = {'status': 'completed'}
        
        # Mock connections
        self.customer.dropbox_connection = Mock()
        self.customer.sharepoint_connection = Mock()
        self.customer.save()
        
        # Run migration task
        migrate_file(self.task.id)
        
        # Verify streaming methods were called
        mock_dropbox.download_file_stream.assert_called_once()
        mock_sharepoint.upload_file_stream.assert_called_once()
        
        # Verify task completed
        self.task.refresh_from_db()
        assert self.task.status == 'completed', f"Expected completed, got {self.task.status}"
        
        print("✅ Test 3 PASSED: Streaming pipeline works end-to-end")
```

### Run Test

```bash
python manage.py test migration.tests.test_streaming_pipeline -v 2

# Expected output:
# test_streaming_pipeline ... ok
```

---

## Test 4: Manual Docker Integration Test

### Objective
Test actual Docker deployment with real file transfer

### Step 1: Start Docker Environment

```bash
cd /path/to/django_file_migrator

# Build and start containers
docker-compose build
docker-compose up -d

# Wait for health check
sleep 10

# Verify services are running
docker ps
# Both web and worker should be "Up"

docker-compose logs web
docker-compose logs worker
```

### Step 2: Monitor Memory During Test

```bash
# In a separate terminal, watch memory usage
watch -n 1 'docker stats django-migrator-worker --no-stream'

# Expected memory output:
# MEM USAGE: 92MB
# LIMIT: 512MB
# MEM %: 17.9%
```

### Step 3: Create Test File and Migrate

```bash
# Create test migration task (via Django admin or API)
python manage.py shell

>>> from migration.models import Customer, MigrationTask, DropboxFile
>>> from django.utils import timezone

# Assuming customer exists
>>> customer = Customer.objects.first()
>>> file = DropboxFile.objects.create(
...     customer=customer,
...     path='/test/100mb.bin',  # Real file in Dropbox
...     is_folder=False,
...     size=104857600,  # 100MB
...     dropbox_id='id-100mb'
... )
>>> task = MigrationTask.objects.create(
...     customer=customer,
...     file=file,
...     sharepoint_path='/Shared Documents/100mb.bin',
...     status='pending'
... )
>>> task.id
123  # Note the task ID

# Queue the migration
>>> from django_q.tasks import async_task
>>> async_task('migration.tasks.migrate_file', task.id)
```

### Step 4: Monitor Progress

```bash
# Terminal 1: Watch Docker memory
watch -n 1 'docker stats django-migrator-worker --no-stream'

# Terminal 2: Watch task status
python manage.py shell

>>> from migration.models import MigrationTask
>>> import time
>>> task = MigrationTask.objects.get(id=123)
>>> while task.status != 'completed':
...     task.refresh_from_db()
...     print(f"Status: {task.status}, Attempts: {task.attempts}")
...     time.sleep(5)
... print("✅ Migration complete!")
```

### Step 5: Verify File Upload

```bash
# Check SharePoint for uploaded file
# Or verify checksum if accessible

>>> task.refresh_from_db()
>>> print(f"Status: {task.status}")
Status: completed
>>> print(f"Error: {task.last_error or 'None'}")
Error: None
```

---

## Test 5: Large File Stress Test (1GB)

### Prerequisites

- 1GB file available in Dropbox or local storage
- Sufficient network bandwidth

### Setup

```bash
# Create 1GB test file locally
dd if=/dev/zero of=/tmp/test_1gb.bin bs=1M count=1024

# Upload to Dropbox (using Dropbox client or API)
# Note the path: /test/1gb.bin
```

### Execution

```bash
# Create migration task
python manage.py shell

>>> task = MigrationTask.objects.create(
...     customer=customer,
...     file=DropboxFile.objects.create(
...         customer=customer,
...         path='/test/1gb.bin',
...         is_folder=False,
...         size=1024*1024*1024,
...         dropbox_id='id-1gb'
...     ),
...     sharepoint_path='/Shared Documents/1gb.bin',
...     status='pending'
... )
>>> from django_q.tasks import async_task
>>> async_task('migration.tasks.migrate_file', task.id)

# Monitor in separate terminals
# Terminal 1: Memory stats
watch -n 1 'docker stats django-migrator-worker --no-stream'

# Terminal 2: Task progress
while true; do
    python manage.py shell <<< "
from migration.models import MigrationTask
t = MigrationTask.objects.get(id=123)
t.refresh_from_db()
print(f'[{datetime.now()}] Status: {t.status}, Attempts: {t.attempts}, Error: {t.last_error}')
"
    sleep 10
done

# Terminal 3: Worker logs
docker logs -f django-migrator-worker
```

### Success Criteria

```
✅ Memory stays under 300MB (safe headroom in 512MB allocation)
✅ Task completes within 1 hour (3600s timeout)
✅ No worker crashes or restarts
✅ File successfully uploaded to SharePoint
✅ Status changes: pending → running → completed
✅ No errors in last_error field
```

### Expected Timeline for 1GB at 5 Mbps

```
00:00 - Task queued
00:01 - Task status: running
00:15 - ~50% downloaded
00:27 - Download complete
00:28 - Upload complete
00:28:30 - Task status: completed
```

---

## Test 6: Parallel Migration Stress Test

### Objective
Verify multiple 1GB migrations can run in parallel without exhausting resources

### Setup

```bash
# Create 3 test files (500MB each)
for i in 1 2 3; do
    dd if=/dev/zero of=/tmp/test_500mb_$i.bin bs=1M count=500
done

# Upload to Dropbox paths:
# /test/500mb_1.bin
# /test/500mb_2.bin
# /test/500mb_3.bin
```

### Execution

```bash
# Create 3 migration tasks
python manage.py shell

>>> for i in range(1, 4):
...     file = DropboxFile.objects.create(
...         customer=customer,
...         path=f'/test/500mb_{i}.bin',
...         is_folder=False,
...         size=500*1024*1024,
...         dropbox_id=f'id-500mb-{i}'
...     )
...     task = MigrationTask.objects.create(
...         customer=customer,
...         file=file,
...         sharepoint_path=f'/Shared Documents/500mb_{i}.bin',
...         status='pending'
...     )
...     from django_q.tasks import async_task
...     async_task('migration.tasks.migrate_file', task.id)
...     print(f"Queued task {task.id}")

# Monitor resource usage
docker stats django-migrator-web django-migrator-worker
```

### Success Criteria

```
✅ 2 tasks run in parallel (limited by 2 workers)
✅ 3rd task waits in queue
✅ Combined memory < 1GB (512MB × 2 workers)
✅ Both tasks complete successfully
✅ 3rd task starts automatically after worker frees
✅ All 3 files uploaded successfully
```

---

## Test 7: Error Recovery

### Objective
Verify graceful failure and recovery when network interruptions occur

### Setup

```bash
# Simulate network failure during migration
# Using tc (traffic control) on Linux:

# Before starting migration:
sudo tc qdisc add dev docker0 root tbf rate 100kbit burst 32kbit latency 400ms

# During migration:
# 1. Let it run for 30 seconds
# 2. Kill network: sudo tc qdisc replace dev docker0 root netem loss 100%
# 3. Wait 30 seconds
# 4. Restore: sudo tc qdisc del dev docker0 root
```

### Execution

```bash
# Queue migration
python manage.py shell
>>> task = MigrationTask.objects.create(...)
>>> async_task('migration.tasks.migrate_file', task.id)

# Monitor task
>>> import time
>>> start = time.time()
>>> while time.time() - start < 120:
...     task.refresh_from_db()
...     print(f"Status: {task.status}, Error: {task.last_error}")
...     time.sleep(5)
```

### Success Criteria

```
✅ Task fails gracefully (doesn't crash worker)
✅ Status changes to 'failed'
✅ last_error contains useful message
✅ Worker remains healthy
✅ Can retry task later
✅ Log contains error details
```

---

## Test Summary

| Test | Purpose | Pass/Fail |
|------|---------|-----------|
| 1 | Unit - Streaming download yields chunks | ⏳ |
| 2 | Unit - Streaming upload buffers correctly | ⏳ |
| 3 | Integration - End-to-end pipeline | ⏳ |
| 4 | Docker - 100MB file migration | ⏳ |
| 5 | Docker - 1GB file stress test | ⏳ |
| 6 | Docker - Parallel migration (3 × 500MB) | ⏳ |
| 7 | Docker - Network failure recovery | ⏳ |

---

## Test Report Template

```markdown
# Streaming Implementation Test Report

**Date:** YYYY-MM-DD
**Tester:** [Name]
**Environment:** Docker on [OS]

## Results Summary

- Test 1 (Download Streaming): ✅ PASS / ❌ FAIL
- Test 2 (Upload Streaming): ✅ PASS / ❌ FAIL
- Test 3 (Pipeline Integration): ✅ PASS / ❌ FAIL
- Test 4 (100MB Docker): ✅ PASS / ❌ FAIL
- Test 5 (1GB Docker): ✅ PASS / ❌ FAIL
- Test 6 (Parallel): ✅ PASS / ❌ FAIL
- Test 7 (Error Recovery): ✅ PASS / ❌ FAIL

## Overall Result: [PASS/FAIL]

## Issues Found

[List any failures or unexpected behavior]

## Performance Notes

- Peak memory usage: XXX MB
- Average transfer rate: XXX Mbps
- Total test duration: XXX minutes

## Sign-off

- [x] Ready for production
- [ ] Needs refinement
```

---

## Next Steps After Passing Tests

1. ✅ All tests pass → Merge to main branch
2. ✅ Deploy to production environment
3. ✅ Run 1GB migration with production data
4. ✅ Monitor for 1 week
5. ✅ Document performance metrics
6. ✅ Enable for all users

---

## Support

If tests fail, check:
- Docker resources (CPU, memory)
- Network connectivity
- Dropbox/SharePoint credentials
- Task worker logs: `docker logs django-migrator-worker`
- Django logs: `docker logs django-migrator-web`

For additional help, see [STREAMING_ARCHITECTURE.md](STREAMING_ARCHITECTURE.md#monitoring--debugging).
