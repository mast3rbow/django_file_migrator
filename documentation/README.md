# Dropbox to SharePoint Migration Application

A Django web application for migrating files from Dropbox Personal to SharePoint Online with support for multiple customers, background task processing using django-q2, and comprehensive state tracking.

## Architecture Overview

### Core Principles

- **Multi-tenant**: Each customer has isolated connections and tasks
- **Async Processing**: All file operations happen in background tasks via django-q2 (database worker)
- **SQLite Database**: Lightweight file-based database for development and low-resource deployments
- **Read-only Indexing**: Dropbox indexing captures metadata only
- **State Persistence**: Database is the source of truth
- **Clean Separation**: Services don't touch the database; views only trigger tasks

### Technology Stack

- **Framework**: Django 4.2.8
- **Database**: SQLite (development) / PostgreSQL (production)
- **Task Queue**: django-q2 1.5.3 with database worker (2 workers, optimal for low-resource)
- **APIs**: Dropbox SDK, Microsoft Graph API
- **Encryption**: Fernet (symmetric encryption at rest)
- **UI Framework**: Semantic UI 2.4.2 (CDN)

### Project Structure

```
dropbox_sp_migrator/
├── manage.py                           # Django management entry point
├── requirements.txt                    # Python dependencies
├── db.sqlite3                          # SQLite database (development)
├── migration.log                       # Application logs
├── dropbox_sp_migrator/
│   ├── __init__.py
│   ├── settings.py                     # Django settings
│   ├── urls.py                         # URL routing
│   ├── wsgi.py                         # WSGI configuration
│   └── qcluster.py                     # django-q2 cluster config
├── migration/
│   ├── __init__.py
│   ├── models.py                       # Database models
│   ├── views.py                        # Web views
│   ├── urls.py                         # App URL patterns
│   ├── admin.py                        # Django admin
│   ├── apps.py                         # App configuration
│   ├── tasks.py                        # django-q2 background tasks
│   ├── services/
│   │   ├── __init__.py
│   │   ├── dropbox_service.py          # Dropbox SDK wrapper
│   │   ├── sharepoint_service.py       # SharePoint Graph API wrapper
│   │   └── verification_service.py     # File verification logic
│   └── templates/migration/
│       ├── dashboard.html              # Customer dashboard
│       ├── customer_list.html          # Customers list
│       └── create_tasks.html           # Task creation form
```

## Database Models

### Customer
Represents a customer/tenant for file migration.

**Fields:**
- `name`: Customer name
- `slug`: Unique URL-friendly identifier
- `created_at`: Creation timestamp

### DropboxConnection
Customer-specific Dropbox authentication (encrypted).

**Fields:**
- `customer` (FK): Reference to Customer (one-to-one)
- `access_token` (encrypted): OAuth access token
- `account_email`: Associated Dropbox account email
- `connected_at`: Connection timestamp

### SharePointConnection
Customer-specific SharePoint authentication (encrypted).

**Fields:**
- `customer` (FK): Reference to Customer (one-to-one)
- `tenant_id`: Azure AD tenant ID
- `client_id`: Azure AD application client ID
- `client_secret` (encrypted): Azure AD application secret
- `connected_at`: Connection timestamp

### DropboxFile
Metadata-only index of Dropbox files (visibility only, never modified during migration).

**Fields:**
- `customer` (FK): Reference to Customer
- `dropbox_id`: Unique Dropbox file identifier
- `path`: File path in Dropbox
- `is_folder`: Boolean flag
- `size`: File size in bytes
- `content_hash`: Dropbox content hash
- `modified_at`: Last modification timestamp
- `indexed_at`: Indexing timestamp

**Unique Constraint:** `(customer, dropbox_id)`

### MigrationTask
Represents a single file migration task.

**Fields:**
- `customer` (FK): Reference to Customer
- `file` (FK): Reference to DropboxFile
- `sharepoint_path`: Destination path in SharePoint
- `status`: One of `pending`, `running`, `completed`, `failed`, `verified`
- `attempts`: Number of migration attempts
- `last_error`: Error message if failed
- `updated_at`: Last status update
- `created_at`: Task creation timestamp

## Service Layer

### DropboxService
Handles all Dropbox interactions.

**Constructor:**
```python
service = DropboxService(dropbox_connection)
```

**Methods:**
- `list_files_recursive(path='', exclude_folders=False)` → List[(metadata, path)]
- `download_file(path)` → Tuple[bytes, metadata]
- `get_file_metadata(path)` → metadata

**Rules:**
- Never reads/writes database
- Takes a `DropboxConnection` scoped to a customer
- Raises `ValueError` on API errors

### SharePointService
Handles all SharePoint Online interactions via Graph API.

**Constructor:**
```python
service = SharePointService(sharepoint_connection, site_id='')
```

**Methods:**
- `upload_file(file_path, file_content)` → dict
- `get_metadata(file_path)` → dict
- `_sanitize_path(path)` → str (static)

**Features:**
- Automatic MSAL token acquisition
- Chunked uploads for large files (320 KB chunks)
- Path sanitization for SharePoint compatibility

**Rules:**
- Never reads/writes database
- Takes a `SharePointConnection` scoped to a customer
- Raises `ValueError` on API errors

### VerificationService
Verifies that migrated files match originals.

**Constructor:**
```python
service = VerificationService(sharepoint_service)
```

**Methods:**
- `verify(task, dropbox_service)` → bool
- `_calculate_hash(content)` → str (static)

**Verification Logic:**
1. Compare file sizes
2. Compare content hash if available
3. Raise `ValueError` if verification fails

## Background Tasks (django-q2)

All tasks are defined in `migration/tasks.py` and queued from views only (never called directly).

### index_dropbox_files(customer_id)
**Purpose:** Index all Dropbox files for a customer.

**Behavior:**
- Reads metadata only (no file content)
- Creates/updates `DropboxFile` records
- Idempotent (safe to re-run)
- Never creates migration tasks

**Error Handling:** Logs errors, doesn't crash worker

### migrate_file(task_id)
**Purpose:** Migrate a single file from Dropbox to SharePoint.

**Flow:**
1. Load `MigrationTask` with related customer and file
2. Set status to `running`, increment attempts
3. Download file from Dropbox using customer's `DropboxService`
4. Upload to SharePoint using customer's `SharePointService`
5. Set status to `completed` or `failed`
6. Clear/set `last_error`

**Error Handling:** 
- Catches all exceptions
- Sets status to `failed` with error message
- Never crashes worker

### verify_file(task_id)
**Purpose:** Verify a migrated file against the original.

**Flow:**
1. Load `MigrationTask` with customer
2. Initialize `VerificationService`
3. Compare file sizes and hashes
4. Update status to `verified` or `failed`

### retry_failed_tasks(customer_id, max_attempts=3)
**Purpose:** Retry failed tasks that haven't exceeded max attempts.

**Flow:**
1. Find all failed tasks for customer with `attempts < max_attempts`
2. Reset status to `pending`
3. Re-queue with `async_task('migration.tasks.migrate_file', task.id)`

## Views

All views require login and only trigger background tasks (no API calls).

### Dashboard (`/migration/customer/<slug>/`)
Customer-scoped dashboard showing:
- Migration statistics (completed, failed, pending, running, verified)
- Connection status (Dropbox, SharePoint)
- Connection forms
- Recent migration tasks
- Action buttons (index, migrate, retry)

### Create Customer (`/migration/customers/create/`)
POST-only view to create a new customer.

### Connect Dropbox (`/migration/customer/<slug>/connect/dropbox/`)
POST-only view to establish customer's Dropbox connection.

**Expected POST data:**
- `access_token`: Dropbox OAuth token
- `account_email`: Associated email

### Connect SharePoint (`/migration/customer/<slug>/connect/sharepoint/`)
POST-only view to establish customer's SharePoint connection.

**Expected POST data:**
- `tenant_id`: Azure AD tenant ID
- `client_id`: Application client ID
- `client_secret`: Application secret

### Start Index (`/migration/customer/<slug>/index/`)
POST-only view to queue `index_dropbox_files` task.

### Create Migration Tasks (`/migration/customer/<slug>/create-tasks/`)
Form to create `MigrationTask` records from indexed files.

### Start Migration (`/migration/customer/<slug>/migrate/`)
POST-only view to queue `migrate_file` for all pending tasks.

### Retry Failed (`/migration/customer/<slug>/retry/`)
POST-only view to retry failed tasks.

## Setup & Configuration

### 1. Environment Setup

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Activate (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Generate Encryption Key

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Save this value to `ENCRYPTION_KEY` environment variable.

### 3. Environment Variables

Create a `.env` file or set environment variables:

```
# Django
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (optional, defaults to SQLite)
DATABASE_URL=postgresql://user:pass@localhost/migrator

# Encryption
ENCRYPTION_KEY=your-encryption-key-from-step-2

# Dropbox OAuth (optional, for OAuth flow)
DROPBOX_CLIENT_ID=your-dropbox-app-id
DROPBOX_CLIENT_SECRET=your-dropbox-app-secret
DROPBOX_REDIRECT_URI=http://localhost:8000/auth/dropbox/callback

# django-q2
Q_WORKERS=4
Q_TIMEOUT=600
Q_RETRY=120
Q_QUEUE_LIMIT=100
Q_BULK=5

# Redis (for production, optional)
REDIS_URL=redis://localhost:6379
```

### 4. Database Setup

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 5. Run Development Server

```bash
# Terminal 1: Django server
python manage.py runserver

# Terminal 2: django-q2 worker
python manage.py qcluster
```

Access the application at `http://localhost:8000/migration/customers/`

### 6. Production Deployment

**Important:** 
- Set `DEBUG=False`
- Use a production database (PostgreSQL recommended)
- Use Redis for django-q2
- Store `SECRET_KEY` and `ENCRYPTION_KEY` securely
- Use environment variables for all sensitive data
- Run multiple workers: `python manage.py qcluster` (behind supervisor/systemd)
- Use HTTPS only

## Usage Workflow

### For Customers

1. **Create Customer** → Go to `/migration/customers/` and create a new customer
2. **Connect Dropbox** → Provide Dropbox OAuth access token
3. **Connect SharePoint** → Provide Azure AD application credentials
4. **Index Files** → Click "Start Indexing" to fetch metadata
5. **Create Tasks** → Go to "Create Tasks" and specify SharePoint base path
6. **Migrate Files** → Click "Start Migration" to begin background migration
7. **Monitor Progress** → Watch the dashboard for real-time status
8. **Retry Failed** → Click "Retry Failed Tasks" if needed
9. **Verify** → Tasks automatically verify after completion

### For Administrators

1. Access Django admin at `/admin/`
2. View customers, connections, indexed files, and migration tasks
3. Use admin actions to retry failed tasks in bulk
4. Monitor logs in `migration.log`

## Security Considerations

### Credential Storage

- Access tokens and secrets are encrypted using Fernet (AES) before storage
- Encryption key must be stored securely (never in source code)
- Database must have backup and access controls

### OAuth Flows

- Dropbox: Use OAuth to get access token (store encrypted)
- SharePoint: Store tenant/client credentials (store secret encrypted)
- Tokens are never logged or displayed in UI

### Multi-tenancy

- Every query filters by customer
- No cross-customer data exposure
- Admin actions respect customer scope

## Logging

Application logs go to `migration.log` with the following format:

```
INFO 2026-01-09 12:34:56,789 tasks - Indexed 150 files for customer Acme Inc
ERROR 2026-01-09 12:35:00,123 tasks - Error migrating file task 42: Connection timeout
```

Log levels:
- `INFO`: Successful operations
- `WARNING`: Retries, skipped items
- `ERROR`: Failures that need attention

## Testing

Run tests with:

```bash
python manage.py test
```

## Admin Features

### Django Admin Panel

- **Customers**: View/filter by creation date, view connection status
- **Connections**: View encrypted credentials (display as `***`)
- **Dropbox Files**: Filter by customer, folder status, size
- **Migration Tasks**: Filter by customer and status, bulk retry failed tasks

### Admin Actions

- **Retry Failed Tasks**: Select failed tasks and retry with one click

## Troubleshooting

### Issue: "Customer has no Dropbox connection"
**Solution:** Use the dashboard to connect Dropbox first

### Issue: Tasks not running
**Solution:** Ensure django-q2 worker is running (`python manage.py qcluster`)

### Issue: "Invalid access token"
**Solution:** Regenerate the access token and reconnect

### Issue: "Tenant ID/Client ID invalid"
**Solution:** Verify Azure AD application settings

### Issue: Database locked (SQLite)
**Solution:** Switch to PostgreSQL for production

## API Reference

### Dropbox Service

```python
from migration.services.dropbox_service import DropboxService

# Initialize
service = DropboxService(customer.dropbox_connection)

# List files (metadata only)
files = service.list_files_recursive()
for metadata, path in files:
    print(f"{path}: {metadata.size} bytes")

# Download file
content, metadata = service.download_file('/path/to/file.pdf')

# Get metadata
metadata = service.get_file_metadata('/path/to/file.pdf')
```

### SharePoint Service

```python
from migration.services.sharepoint_service import SharePointService

# Initialize
service = SharePointService(customer.sharepoint_connection, site_id='')

# Upload file
result = service.upload_file('/Shared Documents/file.pdf', file_content)

# Get metadata
metadata = service.get_metadata('/Shared Documents/file.pdf')
```

### Verification Service

```python
from migration.services.verification_service import VerificationService

# Initialize
service = VerificationService(sharepoint_service)

# Verify
is_valid = service.verify(migration_task, dropbox_service)
```

## License

Proprietary - All rights reserved
