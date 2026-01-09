# API Documentation & Code Examples

## Table of Contents
1. Models API
2. Service Layer API
3. Task API
4. View API
5. Admin API
6. Code Examples

---

## 1. Models API

### Customer Model

```python
from migration.models import Customer

# Create a customer
customer = Customer.objects.create(
    name="Acme Corporation",
    slug="acme-corp"
)

# Retrieve a customer
customer = Customer.objects.get(slug="acme-corp")

# Check if customer has connections
has_dropbox = hasattr(customer, 'dropbox_connection')
has_sharepoint = hasattr(customer, 'sharepoint_connection')

# Get customer's migration tasks
tasks = customer.migration_tasks.all()
completed = customer.migration_tasks.filter(status='completed').count()

# Get customer's indexed files
files = customer.dropbox_files.all()
folders = customer.dropbox_files.filter(is_folder=True)
```

### DropboxConnection Model

```python
from migration.models import DropboxConnection

# Create/update connection
connection, created = DropboxConnection.objects.update_or_create(
    customer=customer,
    defaults={
        'account_email': 'user@example.com',
    }
)

# Set encrypted token
connection.access_token = 'sl.Bxyz123...'  # Uses setter for encryption
connection.save()

# Retrieve and use token
token = connection.access_token  # Automatically decrypted
```

### SharePointConnection Model

```python
from migration.models import SharePointConnection

# Create/update connection
connection, created = SharePointConnection.objects.update_or_create(
    customer=customer,
    defaults={
        'tenant_id': '00000000-0000-0000-0000-000000000000',
        'client_id': '11111111-1111-1111-1111-111111111111',
    }
)

# Set encrypted secret
connection.client_secret = 'secret_abc123xyz'  # Uses setter for encryption
connection.save()

# Retrieve and use secret
secret = connection.client_secret  # Automatically decrypted
```

### DropboxFile Model

```python
from migration.models import DropboxFile

# Create indexed file
file = DropboxFile.objects.create(
    customer=customer,
    dropbox_id='id:a4ayc_80_OEAAAAAAAAAXw',
    path='/Documents/report.pdf',
    is_folder=False,
    size=1024000,
    content_hash='abc123def456',
    modified_at='2026-01-09T12:00:00Z'
)

# Query indexed files
files = DropboxFile.objects.filter(customer=customer, is_folder=False)
large_files = files.filter(size__gt=1000000)
recent = files.order_by('-indexed_at')[:10]

# Check if file already indexed
exists = DropboxFile.objects.filter(
    customer=customer,
    dropbox_id='id:abc123'
).exists()
```

### MigrationTask Model

```python
from migration.models import MigrationTask

# Create migration task
task = MigrationTask.objects.create(
    customer=customer,
    file=dropbox_file,
    sharepoint_path='/Shared Documents/report.pdf',
    status='pending'
)

# Query tasks by status
pending = MigrationTask.objects.filter(customer=customer, status='pending')
completed = MigrationTask.objects.filter(customer=customer, status='completed')
failed = MigrationTask.objects.filter(customer=customer, status='failed')

# Update task status
task.status = 'completed'
task.last_error = ''
task.save(update_fields=['status', 'last_error'])

# Handle failure
task.status = 'failed'
task.last_error = 'Connection timeout'
task.attempts += 1
task.save()

# Check retry eligibility
if task.status == 'failed' and task.attempts < 3:
    # Can retry
    pass
```

---

## 2. Service Layer API

### DropboxService

```python
from migration.services.dropbox_service import DropboxService

# Initialize with customer's connection
service = DropboxService(customer.dropbox_connection)

# List all files (metadata only)
try:
    files = service.list_files_recursive()
    for metadata, path in files:
        print(f"{path}: {metadata.size} bytes")
except ValueError as e:
    print(f"Error: {e}")

# List with filtering
files = service.list_files_recursive(path='/Documents', exclude_folders=True)

# Download a file
try:
    content, metadata = service.download_file('/Documents/report.pdf')
    print(f"Downloaded {metadata.size} bytes")
    # Now use content (bytes object)
except ValueError as e:
    print(f"Download failed: {e}")

# Get file metadata without downloading
try:
    metadata = service.get_file_metadata('/Documents/report.pdf')
    print(f"File size: {metadata.size}")
    print(f"Modified: {metadata.server_modified}")
except ValueError as e:
    print(f"Error: {e}")
```

### SharePointService

```python
from migration.services.sharepoint_service import SharePointService

# Initialize with customer's connection
service = SharePointService(customer.sharepoint_connection, site_id='')

# Upload small file
try:
    file_content = b'Hello, World!'
    result = service.upload_file('/Shared Documents/hello.txt', file_content)
    print("Upload successful")
except ValueError as e:
    print(f"Upload failed: {e}")

# Upload large file (auto-chunked)
try:
    with open('large_file.zip', 'rb') as f:
        content = f.read()
    result = service.upload_file('/Shared Documents/large_file.zip', content)
    print("Large file uploaded")
except ValueError as e:
    print(f"Upload failed: {e}")

# Get file metadata
try:
    metadata = service.get_metadata('/Shared Documents/report.pdf')
    print(f"File size: {metadata['size']}")
    print(f"Created: {metadata['createdDateTime']}")
except ValueError as e:
    print(f"Error: {e}")

# Path sanitization (automatic)
path = service._sanitize_path('Documents/file.pdf')  # → '/Documents/file.pdf'
```

### VerificationService

```python
from migration.services.verification_service import VerificationService

# Initialize with SharePoint service
service = VerificationService(sharepoint_service)

# Verify a migrated file
try:
    is_valid = service.verify(migration_task, dropbox_service)
    if is_valid:
        print("Verification passed!")
    else:
        print("Verification failed!")
except ValueError as e:
    print(f"Verification error: {e}")

# Verification checks:
# 1. Compare file sizes
# 2. Compare content hash if available
# 3. Raise ValueError if mismatch
```

---

## 3. Task API

### Task Queuing from Views

```python
from django_q.tasks import async_task
from django.http import HttpResponseRedirect

# Queue indexing task
async_task('migration.tasks.index_dropbox_files', customer.id)

# Queue migration task
async_task('migration.tasks.migrate_file', task.id)

# Queue verification task
async_task('migration.tasks.verify_file', task.id)

# Queue retry task
async_task('migration.tasks.retry_failed_tasks', customer.id, max_attempts=3)
```

### Task Implementation Pattern

```python
# migration/tasks.py
def my_background_task(customer_id, file_id):
    """
    Background task that operates on a customer's data.
    
    Args:
        customer_id: Customer ID
        file_id: File ID
    """
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        # Load customer
        customer = Customer.objects.get(id=customer_id)
    except Customer.DoesNotExist:
        logger.error(f"Customer {customer_id} not found")
        return
    
    try:
        # Do work
        file = DropboxFile.objects.get(id=file_id, customer=customer)
        # Your logic here
        logger.info(f"Task completed for {customer.name}")
    except Exception as e:
        # Never crash worker
        logger.error(f"Error in my_background_task: {str(e)}")
```

---

## 4. View API

### Creating Views that Queue Tasks

```python
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django_q.tasks import async_task
from migration.models import Customer

@login_required
@require_http_methods(['POST'])
def my_action(request, customer_slug):
    """Action that triggers a background task."""
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # Verify prerequisites
    if not hasattr(customer, 'dropbox_connection'):
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    try:
        # Queue task
        async_task('migration.tasks.my_task', customer.id)
        logger.info(f"Queued task for {customer.name}")
    except Exception as e:
        logger.error(f"Error: {str(e)}")
    
    return redirect('migration:dashboard', customer_slug=customer_slug)
```

---

## 5. Admin API

### Admin Actions

```python
# migration/admin.py
@admin.register(MigrationTask)
class MigrationTaskAdmin(admin.ModelAdmin):
    actions = ['retry_failed_tasks']
    
    def retry_failed_tasks(self, request, queryset):
        """Admin action to retry selected failed tasks."""
        from django_q.tasks import async_task
        
        for task in queryset.filter(status='failed', attempts__lt=3):
            task.status = 'pending'
            task.last_error = ''
            task.save()
            async_task('migration.tasks.migrate_file', task.id)
        
        self.message_user(request, f"Queued {queryset.count()} tasks for retry")
    
    retry_failed_tasks.short_description = "Retry failed tasks"
```

---

## 6. Code Examples

### Complete Workflow Example

```python
from django.shortcuts import redirect
from django_q.tasks import async_task
from migration.models import (
    Customer, DropboxConnection, SharePointConnection,
    DropboxFile, MigrationTask
)

def complete_migration_workflow():
    """Example: Complete migration workflow."""
    
    # 1. Create customer
    customer = Customer.objects.create(
        name="Acme Inc",
        slug="acme-inc"
    )
    
    # 2. Add Dropbox connection
    dropbox_conn = DropboxConnection.objects.create(
        customer=customer,
        account_email='user@example.com'
    )
    dropbox_conn.access_token = 'sl.Bxyz123...'
    dropbox_conn.save()
    
    # 3. Add SharePoint connection
    sharepoint_conn = SharePointConnection.objects.create(
        customer=customer,
        tenant_id='00000000-0000-0000-0000-000000000000',
        client_id='11111111-1111-1111-1111-111111111111'
    )
    sharepoint_conn.client_secret = 'secret123'
    sharepoint_conn.save()
    
    # 4. Queue indexing
    async_task('migration.tasks.index_dropbox_files', customer.id)
    
    # 5. After indexing completes, create migration tasks
    files = DropboxFile.objects.filter(
        customer=customer,
        is_folder=False,
        size__lt=1000000  # Only small files
    )
    
    for file in files:
        MigrationTask.objects.get_or_create(
            customer=customer,
            file=file,
            defaults={
                'sharepoint_path': f'/Shared Documents{file.path}',
                'status': 'pending'
            }
        )
    
    # 6. Start migration
    pending_tasks = MigrationTask.objects.filter(
        customer=customer,
        status='pending'
    )
    for task in pending_tasks:
        async_task('migration.tasks.migrate_file', task.id)
```

### Service Usage Example

```python
from migration.services.dropbox_service import DropboxService
from migration.services.sharepoint_service import SharePointService
from migration.services.verification_service import VerificationService

def migrate_single_file(migration_task):
    """Example: Migrate a single file using services."""
    
    customer = migration_task.customer
    
    # 1. Initialize services
    dropbox_service = DropboxService(customer.dropbox_connection)
    sharepoint_service = SharePointService(
        customer.sharepoint_connection,
        site_id=''
    )
    
    # 2. Download from Dropbox
    file_content, metadata = dropbox_service.download_file(
        migration_task.file.path
    )
    
    # 3. Upload to SharePoint
    sharepoint_service.upload_file(
        migration_task.sharepoint_path,
        file_content
    )
    
    # 4. Verify
    verification_service = VerificationService(sharepoint_service)
    is_valid = verification_service.verify(
        migration_task,
        dropbox_service
    )
    
    return is_valid
```

### Query Examples

```python
from migration.models import MigrationTask, DropboxFile, Customer

# Get customer
customer = Customer.objects.get(slug='acme-inc')

# Get migration statistics
stats = {
    'total': MigrationTask.objects.filter(customer=customer).count(),
    'completed': MigrationTask.objects.filter(
        customer=customer,
        status='completed'
    ).count(),
    'failed': MigrationTask.objects.filter(
        customer=customer,
        status='failed'
    ).count(),
    'pending': MigrationTask.objects.filter(
        customer=customer,
        status='pending'
    ).count(),
}

# Get failed tasks
failed_tasks = MigrationTask.objects.filter(
    customer=customer,
    status='failed'
).order_by('-updated_at')[:10]

# Get large files
large_files = DropboxFile.objects.filter(
    customer=customer,
    size__gt=10000000  # > 10 MB
)

# Get files by type
pdfs = DropboxFile.objects.filter(
    customer=customer,
    path__endswith='.pdf'
)

# Get recently modified files
from django.utils import timezone
from datetime import timedelta

recent = DropboxFile.objects.filter(
    customer=customer,
    modified_at__gte=timezone.now() - timedelta(days=7)
)
```

### Error Handling Examples

```python
from migration.services.dropbox_service import DropboxService
from migration.models import MigrationTask

def handle_errors():
    """Example: Proper error handling."""
    
    task = MigrationTask.objects.get(id=1)
    customer = task.customer
    
    try:
        # Attempt to download
        service = DropboxService(customer.dropbox_connection)
        content, metadata = service.download_file(task.file.path)
    except ValueError as e:
        # Service raised an error
        task.status = 'failed'
        task.last_error = str(e)
        task.attempts += 1
        task.save()
        return
    except Exception as e:
        # Unexpected error
        task.status = 'failed'
        task.last_error = f"Unexpected error: {str(e)}"
        task.attempts += 1
        task.save()
        return
    
    # Success
    task.status = 'completed'
    task.last_error = ''
    task.save()
```

---

## Tips & Best Practices

1. **Always filter by customer** to prevent data leaks
2. **Use `select_related()` and `prefetch_related()`** for performance
3. **Queue tasks from views**, never call them directly
4. **Always log operations** for debugging
5. **Use atomic transactions** for multi-step operations
6. **Never expose encrypted data** in logs or responses
7. **Implement timeouts** for external API calls
8. **Test with multiple customers** to ensure isolation
9. **Monitor queue length** to detect bottlenecks
10. **Archive old tasks** to maintain database performance

---

## Debugging Tips

```python
# Check if task is running
from django_q.models import Task
tasks = Task.objects.filter(task_id='migration.tasks.migrate_file')
for t in tasks:
    print(f"Task: {t.task_id}, Status: {t.task_type}, Result: {t.result}")

# Check log file
import logging
logger = logging.getLogger('migration')
logger.info("Debug message here")

# Inspect encryption
from migration.models import DropboxConnection
conn = DropboxConnection.objects.first()
print(f"Encrypted: {conn._access_token[:50]}...")  # Shows encrypted value
print(f"Decrypted: {conn.access_token}")  # Shows actual token

# Check task queue
from django_q.models import OrmQ
queue = OrmQ.objects.all()
print(f"Queued tasks: {queue.count()}")
```

---

**Last Updated:** January 9, 2026

For additional help, refer to:
- `README.md` - Complete documentation
- `IMPLEMENTATION.md` - Implementation details
- Django Docs: https://docs.djangoproject.com/
- django-q2 Docs: https://django-q2.readthedocs.io/
