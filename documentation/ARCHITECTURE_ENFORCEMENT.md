# Architecture & Enforcement Documentation

## Dual-Connection Requirement Architecture

This document explains how the application enforces that **both Dropbox and SharePoint connections are required** for file migration.

---

## Connection Architecture

### Model Design (Enforces Isolation)

```python
class Customer(models.Model):
    id: int
    name: str
    slug: str (unique)
    created_at: datetime
    
    # Related connections (via OneToOne)
    dropbox_connection: DropboxConnection (OneToOne)
    sharepoint_connection: SharePointConnection (OneToOne)
    
    # Related data
    files: QuerySet[DropboxFile]
    tasks: QuerySet[MigrationTask]
```

**Key**: Each customer has **at most one** of each connection type.

### Dropbox Connection
```python
class DropboxConnection(models.Model):
    customer: ForeignKey(Customer)  # OneToOne relationship
    access_token: BinaryField  # Encrypted
    account_email: str
    created_at: datetime
    updated_at: datetime
```

### SharePoint Connection
```python
class SharePointConnection(models.Model):
    customer: ForeignKey(Customer)  # OneToOne relationship
    tenant_id: str
    client_id: str
    client_secret: BinaryField  # Encrypted
    site_url: str
    drive_id: str
    connected_at: datetime
```

---

## Validation Gates

### Gate 1: File Indexing (Dropbox Only)

**View: `start_index()`**
```python
@login_required
@require_http_methods(['POST'])
def start_index(request, customer_slug):
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # ✅ GATE: Dropbox connection required
    if not hasattr(customer, 'dropbox_connection'):
        logger.warning(f"Attempt to index without Dropbox connection")
        messages.error(request, "Please connect Dropbox first...")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    # Only reaches here if Dropbox is connected
    async_task('migration.tasks.index_dropbox_files', customer.id)
    return redirect('migration:dashboard', customer_slug=customer_slug)
```

**User Experience**:
- If Dropbox NOT connected → Error message, redirect to dashboard
- If Dropbox connected → Indexing starts, background task queued

### Gate 2: Task Creation (Both Required)

**View: `create_migration_tasks()`**
```python
@login_required
def create_migration_tasks(request, customer_slug):
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # ✅ GATE: Both connections required
    if not hasattr(customer, 'dropbox_connection'):
        messages.error(request, "Please connect Dropbox...")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    if not hasattr(customer, 'sharepoint_connection'):
        messages.error(request, "Please connect SharePoint...")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    if request.method == 'POST':
        # Safe to proceed - both connections verified
        # Create migration tasks...
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    # GET: Show form only if both connected
    return render(request, 'migration/create_tasks.html', ...)
```

**User Experience**:
- If Dropbox NOT connected → Error: "Please connect Dropbox"
- If SharePoint NOT connected → Error: "Please connect SharePoint"
- If both connected → Form displayed, tasks can be created

### Gate 3: Migration Start (Both Required)

**View: `start_migration()`**
```python
@login_required
@require_http_methods(['POST'])
def start_migration(request, customer_slug):
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # ✅ GATE: Both connections required
    if not hasattr(customer, 'dropbox_connection'):
        logger.warning(f"Attempt to migrate without Dropbox")
        messages.error(request, "Dropbox connection required...")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    if not hasattr(customer, 'sharepoint_connection'):
        logger.warning(f"Attempt to migrate without SharePoint")
        messages.error(request, "SharePoint connection required...")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    # Only reaches here if both connections exist
    for task in MigrationTask.objects.filter(customer=customer, status='pending'):
        async_task('migration.tasks.migrate_file', task.id)
    
    return redirect('migration:dashboard', customer_slug=customer_slug)
```

**User Experience**:
- If either connection missing → Error message
- If both connected → Migration starts, background tasks queued

---

## Dashboard UI Feedback

### Status Section (Always Visible)

```html
<!-- Connection Status Display -->
<div class="ui eight wide column">
    {% if has_dropbox %}
        <div class="ui success message">
            <i class="check circle icon"></i>
            <span>Dropbox Connected</span>
        </div>
    {% else %}
        <div class="ui error message">
            <i class="times circle icon"></i>
            <span>Dropbox Not Connected</span>
        </div>
    {% endif %}
</div>

<div class="ui eight wide column">
    {% if has_sharepoint %}
        <div class="ui success message">
            <i class="check circle icon"></i>
            <span>SharePoint Connected</span>
        </div>
    {% else %}
        <div class="ui error message">
            <i class="times circle icon"></i>
            <span>SharePoint Not Connected</span>
        </div>
    {% endif %}
</div>
```

### Conditional Sections

**If Both Connected** ✅
```html
<div class="ui segment" style="border-left: 4px solid #27ae60;">
    <h3 class="ui header">
        <i class="check circle green icon"></i>
        Migration Operations Ready
    </h3>
    
    <button class="ui positive button">Start Indexing</button>
    <button class="ui positive button">Create Migration Tasks</button>
    <button class="ui positive button">Start Migration</button>
</div>
```

**If Either Missing** ✗
```html
<div class="ui warning message" style="margin-top: 2rem;">
    <div class="header"><i class="info circle icon"></i> Setup Required</div>
    <p>Both Dropbox and SharePoint must be connected before migration.</p>
    
    <div style="margin-top: 1rem;">
        {% if not has_dropbox %}
            <div><i class="times circle red icon"></i> 
                 <strong>Dropbox:</strong> Not connected</div>
        {% else %}
            <div><i class="check circle green icon"></i> 
                 <strong>Dropbox:</strong> Connected</div>
        {% endif %}
        
        {% if not has_sharepoint %}
            <div><i class="times circle red icon"></i> 
                 <strong>SharePoint:</strong> Not connected</div>
        {% else %}
            <div><i class="check circle green icon"></i> 
                 <strong>SharePoint:</strong> Connected</div>
        {% endif %}
    </div>
</div>
```

---

## Connection Setup Workflow

### Step 1: Create Customer
```
User → Create Customer Form → Database
         (name + slug)        (1 customer created, 0 connections)
```

### Step 2A: Connect Dropbox (OAuth Flow)
```
User → Dashboard → "Connect Dropbox" Form
         ↓ (POST with OAuth token)
    DropboxService → Verify Token → Valid?
         ↓ YES
    Create DropboxConnection → Encrypted in DB
         ↓
    Dashboard Shows: ✓ Dropbox Connected
```

### Step 2B: Connect SharePoint (3-Step Wizard)
```
User → Dashboard → "Start SharePoint Connection"
         ↓ Click
    Step 1: Enter Credentials
         ↓ (form submission)
         ↓ Validate via MSAL
         ↓ Store in session: {tenant_id, client_id, client_secret}
         ↓
    Step 2: Select Site
         ↓ (form submission)
         ↓ Fetch sites from Graph API (using session creds)
         ↓ User selects site
         ↓ Store in session: {site_id, site_url}
         ↓
    Step 3: Select Drive
         ↓ (form submission)
         ↓ Fetch drives from Graph API (using session creds)
         ↓ User selects drive
         ↓ Create SharePointConnection (encrypted)
         ↓ Clear session
         ↓
    Dashboard Shows: ✓ SharePoint Connected
```

### Step 3: Unlock Migration Features
```
Both Connected? YES
    ↓
    Dashboard shows: "Migration Operations Ready"
    ↓
    User can:
    - Start Indexing
    - Create Migration Tasks
    - Start Migration
    - Retry Failed Tasks
```

---

## Data State Transitions

### Customer State Machine

```
┌─────────────────────────────────────┐
│ State 1: Idle                       │
│ - Dropbox: NOT connected            │
│ - SharePoint: NOT connected         │
│ - Available: Create customer only   │
└─────────────────────────────────────┘
          ↓ (User connects Dropbox)
┌─────────────────────────────────────┐
│ State 2: Dropbox Only               │
│ - Dropbox: connected ✓              │
│ - SharePoint: NOT connected ✗       │
│ - Available: Index files (queued)   │
│ - Locked: Migrate files             │
└─────────────────────────────────────┘
          ↓ (User connects SharePoint)
┌─────────────────────────────────────┐
│ State 3: Both Connected ✓✓          │
│ - Dropbox: connected ✓              │
│ - SharePoint: connected ✓           │
│ - Available:                        │
│   - Index files                     │
│   - Create migration tasks          │
│   - Start migration                 │
│   - Retry failed tasks              │
└─────────────────────────────────────┘
          ↓ (Optional: disconnect SharePoint)
┌─────────────────────────────────────┐
│ State 2: Dropbox Only               │
│ - Locked: Cannot create new tasks   │
│ - Note: Existing tasks remain       │
└─────────────────────────────────────┘
```

---

## Error Scenarios

### Scenario 1: Try to Migrate Without Dropbox

```
User clicks "Start Migration"
         ↓
start_migration() view
         ↓
Check: hasattr(customer, 'dropbox_connection')?
         ↓ FALSE
         ↓
Log warning: "Attempt to migrate without Dropbox"
         ↓
Display message: "Dropbox connection is required"
         ↓
Redirect to dashboard
         ↓
User sees: ✗ Dropbox NOT connected, ✓ SharePoint connected
         ↓
User must: Click "Connect Dropbox" first
```

### Scenario 2: Try to Migrate Without SharePoint

```
User clicks "Start Migration"
         ↓
start_migration() view
         ↓
Check: Dropbox? ✓ YES
Check: SharePoint? ✗ NO
         ↓
Log warning: "Attempt to migrate without SharePoint"
         ↓
Display message: "SharePoint connection is required"
         ↓
Redirect to dashboard
         ↓
User sees: ✓ Dropbox connected, ✗ SharePoint NOT connected
         ↓
User must: Click "Start SharePoint Connection" first
```

### Scenario 3: Dropbox Token Expires

```
User tries to index files
         ↓
Dropbox API returns 401 (Unauthorized)
         ↓
background task catches error
         ↓
Log error: "Dropbox authentication failed"
         ↓
MigrationTask.status = 'failed'
         ↓
Dashboard shows: Task failed
         ↓
User must: Re-connect Dropbox (get new token)
         ↓
Retry failed tasks
```

---

## Security: Why Both Connections?

### Architecture Benefits

1. **Isolation**: Each customer's connections isolated in DB
2. **Encryption**: Both token types encrypted at rest
3. **Validation**: SharePoint credentials validated before saving
4. **Session Security**: Wizard uses sessions, not URLs
5. **Access Control**: Both connections required at view level

### Threat Prevention

| Threat | Mitigation |
|--------|-----------|
| Unauthorized access | Login required + customer scoping |
| Credential theft | Fernet encryption at rest |
| Token leakage | Not logged, not in URLs |
| Invalid SharePoint config | 3-step validation before save |
| Accidental deletion | Views trigger tasks only |
| Cross-customer access | Query-level customer filter |

---

## Enforcement Matrix

| Operation | Dropbox | SharePoint | Allowed |
|-----------|---------|------------|---------|
| View dashboard | - | - | ✓ (always) |
| Connect Dropbox | - | - | ✓ (always) |
| Connect SharePoint | - | - | ✓ (always) |
| Index files | ✓ | - | ✓ |
| Index files | ✗ | ✓ | ✗ (error) |
| Create tasks | ✓ | ✓ | ✓ |
| Create tasks | ✓ | ✗ | ✗ (error) |
| Create tasks | ✗ | ✓ | ✗ (error) |
| Create tasks | ✗ | ✗ | ✗ (error) |
| Start migration | ✓ | ✓ | ✓ |
| Start migration | ✓ | ✗ | ✗ (error) |
| Start migration | ✗ | ✓ | ✗ (error) |
| Start migration | ✗ | ✗ | ✗ (error) |

---

## Summary

✅ **Both connections enforced at:**
- **Model level** - OneToOne relationships per customer
- **View level** - `hasattr()` checks before operations
- **UI level** - Conditional display of forms/buttons
- **Logic level** - Background tasks require both

✅ **Clear user feedback:**
- Connection status always visible
- Missing connections shown as errors
- Operations locked until both configured
- Error messages guide user to missing connection

✅ **Security maintained:**
- Encrypted credential storage
- Session-based wizard validation
- Customer-scoped database queries
- No credential exposure in logs

The application is **architecturally impossible** to use for migration without **both** Dropbox and SharePoint connections configured.
