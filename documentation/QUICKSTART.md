# Quick Start Guide

Get your Django File Migrator up and running in 10 minutes.

## Prerequisites

- Python 3.8+
- pip (Python package manager)
- Git (optional)

## Installation

### 1. Install Dependencies

```bash
# Navigate to project directory
cd django_file_migrator

# Install required packages
pip install -r requirements.txt
```

### 2. Generate Encryption Key

```bash
# Generate and set encryption key
python manage.py generate_encryption_key
```

This creates an `ENCRYPTION_KEY` environment variable. Save this value!

**For Windows (PowerShell):**
```powershell
$env:ENCRYPTION_KEY = "your-generated-key-here"
```

**For Linux/Mac (Bash):**
```bash
export ENCRYPTION_KEY="your-generated-key-here"
```

### 3. Initialize Database

```bash
# Apply migrations
python manage.py migrate

# Create superuser for admin access
python manage.py createsuperuser
```

Follow the prompts to create your admin account.

### 4. Start Development Server

**Terminal 1 - Django Dev Server:**
```bash
python manage.py runserver
```

**Terminal 2 - Background Task Worker (Database-backed):**
```bash
python manage.py qcluster
```

You should see:
```
Terminal 1: Starting development server at http://127.0.0.1:8000/
Terminal 2: Starting django-q cluster with database worker
```

**Note**: This setup uses:
- **SQLite database** for lightweight development
- **Database worker** for task queue (tasks stored in DB, minimal overhead)
- **2 worker processes** optimized for low-resource environments

## First Migration

### Step 1: Access the Application

Open your browser and go to:
```
http://localhost:8000/migration/customers/
```

Log in with your superuser credentials (created in step 3).

### Step 2: Create a Customer

1. Fill in customer details:
   - **Name**: Your company name (e.g., "Acme Corp")
   - **Slug**: URL-safe identifier (e.g., "acme-corp")
2. Click **Create Customer**

### Step 3: Connect Dropbox

1. Get a Dropbox OAuth token:
   - Go to https://www.dropbox.com/developers/apps
   - Create or select an app
   - Generate an OAuth access token
   
2. On the customer dashboard:
   - Paste the access token
   - Enter the associated email
   - Click **Connect Dropbox**

### Step 4: Connect SharePoint (3-Step Wizard)

#### Substep A: Register Azure AD App
1. Go to https://portal.azure.com
2. Create a new app registration:
   - Name: "File Migrator"
   - Select your organization type
3. Note these values:
   - **Directory (Tenant) ID** - from Properties
   - **Application (Client) ID** - from Overview
4. Create a client secret:
   - Go to Certificates & secrets
   - Click "New client secret"
   - Copy the Value

#### Substep B: Set Permissions
1. In Azure Portal, go to API permissions
2. Add permissions for Microsoft Graph:
   - `Sites.Read.All`
   - `Files.ReadWrite.All`
3. Click **Grant admin consent**

#### Substep C: Connect in Application
1. Click **Start SharePoint Connection**
2. **Step 1**: Enter your Azure AD credentials
   - Tenant ID
   - Client ID
   - Client Secret
   - Click **Validate & Continue**
3. **Step 2**: Select your SharePoint site
   - Choose from list
   - Click **Continue**
4. **Step 3**: Select document library
   - Choose target library (e.g., "Shared Documents")
   - Click **Complete Connection**

### Step 5: Index Dropbox Files

1. On customer dashboard, click **Start Indexing**
2. Watch the status (takes 10-30 seconds for typical Dropbox)
3. "Indexed files" count will increase

### Step 6: Create Migration Tasks

1. Click **Create Migration Tasks**
2. Options:
   - **Exclude Folders** - Leave unchecked to migrate folders too
   - **SharePoint Base Path** - Where to put files (e.g., "/" or "/imports")
3. Click **Create Migration Tasks**

### Step 7: Start Migration

1. Click **Start Migration**
2. Watch "Running" and "Completed" counts increase
3. Recent tasks table shows progress
4. Refresh dashboard every 10 seconds (auto-refresh available)

### Step 8: Monitor Progress

The dashboard shows:
- **Total Tasks** - Total files to migrate
- **Completed** - Successfully transferred ✓
- **Failed** - Issues during transfer ✗
- **Pending** - Waiting to process
- **Running** - Currently transferring
- **Verified** - Integrity confirmed ✓

## Common Tasks

### View Task Details

1. Dashboard shows "Recent Tasks" table
2. Each row shows:
   - File path from Dropbox
   - Target SharePoint path
   - Current status
   - Number of retry attempts
   - Last update timestamp

### Retry Failed Tasks

If any tasks fail:
1. Identify failed tasks in recent tasks table
2. Click **Retry Failed Tasks**
3. Failed tasks are re-queued (up to 3 attempts by default)

### Access Admin Panel

Go to: `http://localhost:8000/admin/`

Features:
- View all customers, files, and tasks
- Edit task properties
- Filter by status or customer
- Bulk retry failed tasks

## Troubleshooting

### SharePoint Connection Fails

**Problem**: "Invalid credentials" error at step 1

**Solutions**:
1. Verify Azure credentials copied exactly (no spaces)
2. Check **Grant admin consent** was clicked in Azure Portal
3. Wait 5 minutes after granting permissions (Azure propagation)
4. Verify API permissions show `Sites.Read.All` and `Files.ReadWrite.All`

### Files Not Indexing

**Problem**: "Indexed files" doesn't increase

**Solutions**:
1. Verify Dropbox connection is active (dashboard shows "Dropbox Connected")
2. Check access token hasn't expired in Dropbox app
3. Check django-q cluster is running (Terminal 2)
4. Check logs for errors:
   ```bash
   tail -f migration.log
   ```

### Migration Tasks Fail

**Problem**: Tasks stuck in "failed" status

**Solutions**:
1. Check both connections are still active
2. Click **Retry Failed Tasks** to re-attempt
3. Check SharePoint quota isn't exceeded
4. Check file paths don't contain invalid characters
5. Review error messages in admin panel under task details

### Performance Issues

**Problem**: Slow migration or indexing

**Solutions**:
1. Verify django-q cluster has 4+ workers:
   ```bash
   grep "workers:" migration/settings.py
   ```
2. Check available disk space
3. Reduce concurrent files by limiting task count
4. Consider running during off-peak hours

## Environment Variables

Required for production:

```bash
# Django
DJANGO_SECRET_KEY=your-secret-key-here
DEBUG=False  # Set to False in production
ALLOWED_HOSTS=localhost,127.0.0.1,yourdomain.com

# Database (if not using SQLite)
DATABASE_URL=postgresql://user:password@localhost:5432/migrator

# Encryption
ENCRYPTION_KEY=your-generated-encryption-key

# Optional
LOG_LEVEL=INFO
Q_WORKERS=4
Q_TIMEOUT=600
```

## Production Deployment

### Using PostgreSQL

1. Install PostgreSQL
2. Create database:
   ```bash
   createdb django_file_migrator
   ```

3. Update `.env`:
   ```
   DATABASE_URL=postgresql://user:password@localhost:5432/django_file_migrator
   DEBUG=False
   ```

4. Install psycopg2:
   ```bash
   pip install psycopg2-binary
   ```

5. Run migrations:
   ```bash
   python manage.py migrate
   ```

### Using SQLite (Lightweight - Recommended for Low Resources)

SQLite is already configured and works great for:
- Development environments
- Low-traffic deployments
- Single-server setups
- Testing and demos

**No additional setup needed!** Just use the default `db.sqlite3` file.

### Using Gunicorn

1. Install Gunicorn:
   ```bash
   pip install gunicorn
   ```

2. Run:
   ```bash
   gunicorn django_file_migrator.wsgi --workers 4 --bind 0.0.0.0:8000
   ```

### Using Systemd (Linux)

Create `/etc/systemd/system/migrator.service`:
```ini
[Unit]
Description=Django File Migrator
After=network.target

[Service]
Type=notify
User=www-data
WorkingDirectory=/path/to/django_file_migrator
ExecStart=/usr/bin/python manage.py qcluster
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable migrator
sudo systemctl start migrator
```

## Architecture

### Components

1. **Django Web Framework**: HTTP request handling
2. **PostgreSQL**: Production database (SQLite for dev)
3. **django-q2**: Background task processing
4. **Dropbox SDK**: File operations
5. **Microsoft Graph API**: SharePoint operations
6. **MSAL**: Azure AD authentication

### Data Flow

```
User Request
    ↓
Django View (validates + logs)
    ↓
Check Connections
    ↓
Queue Background Task
    ↓
Return to Dashboard
    ↓
Background Worker (async)
    ↓
Service Layer (Dropbox/SharePoint)
    ↓
Update Database
    ↓
User sees progress on dashboard
```

### Security

- ✅ All credentials encrypted at rest (Fernet)
- ✅ Customer isolation (scoped queries)
- ✅ Session validation for 3-step wizard
- ✅ Login required on all views
- ✅ Error messages never expose credentials

## Support & Logging

### View Logs

```bash
# Development - console output
# See both Terminal 1 and Terminal 2 for logs

# Production - log file
tail -f migration.log

# Watch real-time logs
tail -f migration.log | grep "MIGRATION"
```

### Debug Mode

For detailed task debugging:

1. Edit `settings.py`:
   ```python
   LOGGING['loggers']['migration']['level'] = 'DEBUG'
   ```

2. Restart both services:
   ```bash
   Ctrl+C on both terminals
   python manage.py runserver
   python manage.py qcluster
   ```

## Next Steps

- Read [WORKFLOW.md](WORKFLOW.md) for detailed workflow documentation
- Check [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for complete feature list
- Review [settings.py](django_file_migrator/settings.py) for configuration options
- Explore [admin panel](http://localhost:8000/admin/) to manage data

## Getting Help

1. Check logs for errors: `tail -f migration.log`
2. Verify both Django and qcluster are running
3. Ensure ENCRYPTION_KEY environment variable is set
4. Check Azure AD permissions were granted with admin consent
5. Verify Dropbox token hasn't expired

---

**Happy migrating! 🚀**
