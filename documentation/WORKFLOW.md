# Django File Migrator - Complete Workflow Guide

## Customer Migration Workflow

This document outlines the complete workflow for setting up a customer and migrating their files from Dropbox to SharePoint Online.

---

## Phase 1: Customer Setup

### Step 1: Create a Customer
1. Navigate to **Customers** page
2. Fill in:
   - **Customer Name** (e.g., "Acme Corp")
   - **Customer Slug** (e.g., "acme-corp") - must be unique and URL-safe
3. Click **Create Customer**
4. You're now on the customer's dashboard

---

## Phase 2: Connection Setup (Both Required)

The customer must configure **both** Dropbox and SharePoint connections before any migration can occur.

### Step 2A: Connect Dropbox
1. On the customer dashboard, locate the **"Connect Dropbox"** section
2. Obtain a Dropbox OAuth access token:
   - Go to [Dropbox App Console](https://www.dropbox.com/developers/apps)
   - Create a new app or select existing one
   - Generate an access token in the **Settings** tab
3. Enter:
   - **Access Token** (generated from Dropbox)
   - **Account Email** (the Dropbox account email)
4. Click **Connect Dropbox**
5. Status will change to **"Dropbox Connected"** ✓

**What happens next:**
- Connection credentials are encrypted and stored in database
- Ready for file indexing

### Step 2B: Connect SharePoint Online (3-Step Wizard)
1. On the customer dashboard, locate the **"Start SharePoint Connection"** button
2. Click **Start SharePoint Connection**

#### Step 1: Enter Azure AD Credentials
You need to set up an Azure AD application:
1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** → **App registrations**
3. Click **New registration**
4. Fill in:
   - **Name** (e.g., "Dropbox to SharePoint Migrator")
   - **Supported account types** (select your organization)
5. Copy these values:
   - **Directory (Tenant) ID** - from Properties page
   - **Application (Client) ID** - from Overview page
6. Go to **Certificates & secrets** → **New client secret**
   - Copy the secret **Value** (not ID)
7. Grant API permissions:
   - Click **API permissions** → **Add a permission**
   - Select **Microsoft Graph** → **Application permissions**
   - Search for and add:
     - `Sites.Read.All`
     - `Files.ReadWrite.All`
   - Click **Grant admin consent**
8. Enter the three credentials and click **Validate & Continue**

#### Step 2: Select SharePoint Site
- A list of available SharePoint sites appears
- Select your target SharePoint site
- Click **Continue**

#### Step 3: Select Document Library
- A list of document libraries (drives) in the selected site appears
- Select your target document library (e.g., "Shared Documents")
- Click **Complete Connection**
- Status will change to **"SharePoint Connected"** ✓

**What happens next:**
- Connection credentials are encrypted and stored
- All migration operations become available

---

## Phase 3: File Indexing

### Step 3: Index Dropbox Files
This scans the connected Dropbox account and catalogs all files.

1. On the dashboard, click **Start Indexing**
2. A background task will:
   - List all files recursively from Dropbox
   - Store metadata (name, path, size, modified date)
   - Run in the background (check recent tasks table)

**Duration:** Depends on file count (typically 5-30 seconds for thousands of files)

**Result:** 
- See number increase in statistics
- Files ready for migration task creation

---

## Phase 4: Migration Preparation

### Step 4: Create Migration Tasks
This prepares the actual migration by creating task records for each file.

1. Click **Create Migration Tasks**
2. Configure:
   - **Exclude Folders** (checkbox) - only migrate files, not empty folders
   - **SharePoint Base Path** (e.g., `/` or `/imports`) - where files will be uploaded
3. Click **Create Migration Tasks**

**What happens:**
- One migration task is created per file
- Tasks are marked as "pending"
- Stored with calculated SharePoint destination paths

**Note:** You must have both Dropbox and SharePoint connected or the form won't appear.

---

## Phase 5: File Migration

### Step 5: Start Migration
This begins the actual file transfer from Dropbox to SharePoint.

1. Click **Start Migration**
2. Background tasks will:
   - Download file from Dropbox
   - Upload to SharePoint at calculated path
   - Chunked upload (automatic for large files >4MB)
   - Track progress and status
   - Retry on transient failures (up to 3 attempts by default)

**What happens:**
- "Running" count increases
- Files move from pending → running → completed
- Each completed file shows timestamp

**Duration:** Depends on:
- Number of files
- Average file size
- Network bandwidth
- SharePoint quota limits

---

## Phase 6: Verification & Retry

### Step 6: Verify Migrated Files (Automatic)
After migration completes, verification runs:
- Compares file sizes
- Verifies content integrity
- Marks files as "verified"

### Step 7: Retry Failed Tasks (If Needed)
If any tasks fail:
1. Check the **Recent Tasks** table - see failed items
2. Click **Retry Failed Tasks**
3. Failed tasks are re-queued with same logic
4. Retry up to max_attempts (default: 3)

---

## Complete Workflow Summary

```
┌─────────────────────────────────────────────┐
│ 1. Create Customer                          │
│    - Name + Slug                            │
└─────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────┐
│ 2. Connect Sources (Both Required)          │
│    ├─ Dropbox: OAuth Token                  │
│    └─ SharePoint: Azure AD Credentials      │
└─────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────┐
│ 3. Index Dropbox Files                      │
│    - Background task scans & catalogs       │
└─────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────┐
│ 4. Create Migration Tasks                   │
│    - One task per file with destination     │
└─────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────┐
│ 5. Start Migration                          │
│    - Download from Dropbox                  │
│    - Upload to SharePoint                   │
│    - Track status & retry failures          │
└─────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────┐
│ 6. Verify Files                             │
│    - Compare sizes & integrity              │
└─────────────────────────────────────────────┘
```

---

## Architecture Constraints (Enforced)

✅ **Both connections required** - Cannot start migration without both Dropbox and SharePoint
✅ **Customer-scoped connections** - Each customer has separate credentials
✅ **Encrypted credentials** - All credentials stored encrypted at rest
✅ **Background processing** - All file operations run asynchronously via django-q2
✅ **Automatic chunking** - Large files automatically chunked for upload
✅ **Retry logic** - Failed tasks automatically retry up to max attempts
✅ **Session-based wizard** - SharePoint 3-step flow uses sessions to validate before saving

---

## Troubleshooting

### SharePoint Connection Fails at Step 1
- **Verify Azure AD credentials** are copied exactly (no spaces)
- **Check admin consent** granted for Microsoft Graph permissions
- **Verify API permissions** include Sites.Read.All and Files.ReadWrite.All
- **Tenant ID format** should be UUID format (12345678-1234-1234-1234-123456789012)

### Files Not Indexing
- **Check Dropbox connection** is active
- **Verify access token** hasn't expired
- **Check Dropbox quota** - if account is full, might affect API calls

### Migration Tasks Fail
- **Check both connections** are still active
- **Verify SharePoint quotas** aren't exceeded
- **Check file paths** don't contain invalid SharePoint characters
- **Review recent tasks** table for specific error messages
- **Use Retry Failed Tasks** to re-queue after fixing issues

### No Sites/Libraries Appear in Wizard
- **Grant admin consent** in Azure Portal for all permissions
- **Verify Sites.Read.All permission** exists in API permissions
- **Wait a few minutes** after granting permissions (Azure propagation delay)
- **Check user permissions** - ensure account has access to target site

---

## Key Features

- **Multi-tenant** - Isolated customer data with proper scoping
- **Encrypted credentials** - Uses Fernet symmetric encryption
- **Background processing** - Non-blocking async tasks via django-q2
- **Smart chunking** - Automatic file chunking for large uploads
- **Session-based validation** - 3-step SharePoint wizard validates before saving
- **Comprehensive logging** - All operations logged for audit trail
- **Automatic retry** - Failed tasks retry with exponential backoff
- **Visual progress** - Dashboard shows real-time migration status
- **Admin panel** - Full Django admin for customer/task management

---

## Files Involved

- **Models** - `migration/models.py` (Customer, connections, files, tasks)
- **Services** - `migration/services/*.py` (Dropbox, SharePoint, verification)
- **Views** - `migration/views.py` (HTTP handlers for each phase)
- **Tasks** - `migration/tasks.py` (Background jobs)
- **Utilities** - `migration/utils/sharepoint_utils.py` (Helper for Azure AD)
- **Templates** - `migration/templates/migration/*.html` (Semantic UI interface)

---

## Next Steps

1. **Create your first customer** in the application
2. **Connect Dropbox** with a valid OAuth token
3. **Connect SharePoint** using the 3-step wizard
4. **Index files** from Dropbox
5. **Create migration tasks** with destination paths
6. **Start migration** and monitor in dashboard
7. **Verify completion** when all tasks are complete
