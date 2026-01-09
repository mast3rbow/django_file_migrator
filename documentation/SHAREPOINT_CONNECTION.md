# Django File Migrator - SharePoint Connection Implementation

## Overview

Successfully implemented a **3-step customer-scoped SharePoint Online connection wizard** with Azure AD validation, credential encryption, and session-based credential management.

## Architecture

### Core Components

1. **Models** (`migration/models.py`)
   - `SharePointConnection`: Stores encrypted tenant_id, client_id, client_secret, site_url, drive_id per customer
   - Credentials encrypted with Fernet using ENCRYPTION_KEY environment variable
   - OneToOne relationship with Customer for multi-tenancy

2. **Service Layer** (`migration/services/sharepoint_service.py`)
   - `SharePointService`: Handles Microsoft Graph API interactions
   - Methods: `upload_file()`, `get_metadata()`, `create_folder()`, `_sanitize_path()`
   - Automatic token refresh on 401 responses
   - Chunked uploads for files > 4MB

3. **Utilities** (`migration/utils/sharepoint_utils.py`)
   - `SharePointConnectionHelper`: Static methods for credential validation and Graph API operations
   - Methods:
     - `validate_credentials(tenant_id, client_id, client_secret)`: Returns (is_valid, error_message)
     - `get_access_token(tenant_id, client_id, client_secret)`: Returns access token string
     - `get_sites_list(access_token)`: Returns available SharePoint sites
     - `get_drives(access_token, site_id)`: Returns document libraries in site

### Views Implementation

#### Step 1: Credential Entry (`connect_sharepoint_step1`)
- **GET**: Displays form with help text for finding Azure AD values
- **POST**: 
  - Validates credentials using `SharePointConnectionHelper.validate_credentials()`
  - Stores in session as `sp_creds_{customer_slug}`
  - Redirects to step 2

#### Step 2: Site Selection (`connect_sharepoint_step2`)
- **GET**: 
  - Retrieves credentials from session
  - Fetches access token
  - Displays available SharePoint sites
- **POST**: 
  - Stores selected site_id and site_url in session
  - Redirects to step 3

#### Step 3: Library Selection (`connect_sharepoint_step3`)
- **GET**: 
  - Retrieves site_id from session
  - Fetches available document libraries (drives)
  - Displays drive selection form
- **POST**: 
  - Creates/updates `SharePointConnection` model with all credentials
  - Clears session
  - Redirects to dashboard with success message

### Templates

All templates use **Semantic UI 2.4.2** framework with visual step indicators.

1. **base.html**: Common layout with gradient header, Semantic UI resources
2. **connect_sharepoint_step1.html**: 
   - Credential form with field descriptions
   - Help text with Azure AD setup instructions
   - Links to Azure Portal documentation
3. **connect_sharepoint_step2.html**: 
   - Radio button site selection
   - Step indicator showing progress (1/3 completed, 2/3 active)
   - Back button to step 1
4. **connect_sharepoint_step3.html**: 
   - Radio button drive/library selection
   - Step indicator showing progress (2/3 completed, 3/3 active)
   - Back button to step 2

### Message System

All views include comprehensive Django messages framework feedback:
- **Success messages**: Connection established, credential validated
- **Error messages**: Invalid credentials, API failures, session timeouts
- **Messages display**: Auto-dismissible with close button, color-coded (error/success/warning)

### URL Routing

```python
# SharePoint connection 3-step process
path('customer/<slug:customer_slug>/connect/sharepoint/step1/', ..., name='connect_sharepoint_step1')
path('customer/<slug:customer_slug>/connect/sharepoint/step2/', ..., name='connect_sharepoint_step2')
path('customer/<slug:customer_slug>/connect/sharepoint/step3/', ..., name='connect_sharepoint_step3')
```

## Security Features

1. **Credential Encryption**: All credentials encrypted at rest using Fernet (symmetric encryption)
2. **Session-Based Staging**: Temporary credentials stored in session only during connection setup
3. **Validation Before Storage**: Credentials validated against Azure AD before database persistence
4. **Atomic Transactions**: Connection creation wrapped in atomic() to prevent partial saves
5. **Environment Variable Protection**: ENCRYPTION_KEY loaded from environment, never hardcoded

## User Experience Flow

```
Start Dashboard
    ↓
Click "Start SharePoint Connection" button
    ↓
Step 1: Enter Azure AD Credentials
    ↓ (validation succeeds)
Step 2: Select SharePoint Site
    ↓ (site selected)
Step 3: Select Document Library
    ↓ (library selected, connection created)
Success Message → Dashboard
```

## Dependencies

- **django-msal** (MSAL for Azure AD): Credential validation and token acquisition
- **requests**: HTTP client for Graph API calls
- **django-q2**: Background task processing
- **cryptography (Fernet)**: Credential encryption

## Migration Task Integration

Once SharePoint connection established:
1. User indexes Dropbox files (background task)
2. User creates migration tasks with base SharePoint path
3. Background workers download files from Dropbox
4. Files uploaded to connected SharePoint site/drive
5. File integrity verified post-upload
6. Completed tasks marked as verified

## Testing Checklist

- [ ] Create customer via dashboard
- [ ] Navigate to step 1 of SharePoint connection
- [ ] Enter valid Azure AD credentials
- [ ] Verify step 1 validates and progresses to step 2
- [ ] Verify step 2 displays available SharePoint sites
- [ ] Select a site and progress to step 3
- [ ] Verify step 3 displays document libraries
- [ ] Select a library and complete connection
- [ ] Verify connection saved to database
- [ ] Verify success message displays
- [ ] Verify dashboard shows "SharePoint Connected"
- [ ] Test session timeout (wait > session expiry, attempt step 2)
- [ ] Test invalid credentials error handling
- [ ] Test "Back" buttons between steps
- [ ] Test Dropbox connection form messages display

## Configuration Notes

### Azure AD Application Setup (Customer Reference)

1. Register app in Azure Portal
2. Grant permissions:
   - Microsoft Graph → Sites.Read.All
   - Microsoft Graph → Files.ReadWrite.All
3. Grant admin consent
4. Create client secret
5. Copy tenant ID, client ID, secret value → Provide to wizard

### Environment Variables Required

```bash
export ENCRYPTION_KEY=<base64_encoded_fernet_key>
export SECRET_KEY=<django_secret_key>
```

Generate ENCRYPTION_KEY:
```bash
python manage.py generate_encryption_key
```

## Files Modified/Created

**Created:**
- `migration/utils/sharepoint_utils.py` - Connection helper class
- `migration/templates/migration/base.html` - Base template
- `migration/templates/migration/connect_sharepoint_step1.html` - Step 1 form
- `migration/templates/migration/connect_sharepoint_step2.html` - Site selection
- `migration/templates/migration/connect_sharepoint_step3.html` - Library selection

**Modified:**
- `migration/views.py` - Added 3 step views, enhanced message feedback
- `migration/models.py` - Updated SharePointConnection with site_url, drive_id fields
- `migration/urls.py` - Updated routing for 3-step process
- `migration/templates/migration/dashboard.html` - Updated SharePoint button to link to step1

## Next Steps

1. Test the complete 3-step flow with real Azure AD credentials
2. Verify Graph API calls complete successfully
3. Implement migration task execution for files uploaded to SharePoint
4. Add logging for audit trail
5. Consider adding step back-button functionality with session restoration
