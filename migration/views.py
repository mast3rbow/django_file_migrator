"""Views for the migration application."""
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.contrib import messages
from django_q.tasks import async_task
from migration.models import Customer, DropboxConnection, SharePointConnection, MigrationTask, DropboxFile
from migration.utils.sharepoint_utils import SharePointConnectionHelper
import logging

logger = logging.getLogger(__name__)


@login_required
def dashboard(request, customer_slug):
    """
    Customer dashboard showing migration status.
    
    Args:
        customer_slug: Slug of the customer
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # Fetch migration statistics
    total_tasks = MigrationTask.objects.filter(customer=customer).count()
    completed_tasks = MigrationTask.objects.filter(customer=customer, status='completed').count()
    failed_tasks = MigrationTask.objects.filter(customer=customer, status='failed').count()
    pending_tasks = MigrationTask.objects.filter(customer=customer, status='pending').count()
    running_tasks = MigrationTask.objects.filter(customer=customer, status='running').count()
    verified_tasks = MigrationTask.objects.filter(customer=customer, status='verified').count()
    
    # Fetch recent tasks
    recent_tasks = MigrationTask.objects.filter(customer=customer).select_related('file')[:20]
    
    # Check connections
    has_dropbox = hasattr(customer, 'dropbox_connection')
    has_sharepoint = hasattr(customer, 'sharepoint_connection')
    
    context = {
        'customer': customer,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'failed_tasks': failed_tasks,
        'pending_tasks': pending_tasks,
        'running_tasks': running_tasks,
        'verified_tasks': verified_tasks,
        'recent_tasks': recent_tasks,
        'has_dropbox': has_dropbox,
        'has_sharepoint': has_sharepoint,
    }
    
    return render(request, 'migration/dashboard.html', context)


@login_required
@require_http_methods(['POST'])
def create_customer(request):
    """
    Create a new customer.
    
    Expected POST data:
    - name: Customer name
    - slug: Customer slug
    """
    name = request.POST.get('name', '').strip()
    slug = request.POST.get('slug', '').strip()
    
    if not name or not slug:
        logger.warning("Attempted to create customer with missing fields")
        messages.error(request, "Customer name and slug are required")
        return redirect('migration:customers')
    
    try:
        customer = Customer.objects.create(name=name, slug=slug)
        logger.info(f"Created customer: {customer.name}")
        messages.success(request, f"Customer '{customer.name}' created successfully")
        return redirect('migration:dashboard', customer_slug=customer.slug)
    except Exception as e:
        logger.error(f"Error creating customer: {str(e)}")
        messages.error(request, f"Error creating customer: {str(e)}")
        return redirect('migration:customers')


@login_required
@require_http_methods(['POST'])
def connect_dropbox(request, customer_slug):
    """
    Connect Dropbox for a customer.
    
    Expected POST data:
    - access_token: Dropbox OAuth access token
    - account_email: Email associated with Dropbox account
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    access_token = request.POST.get('access_token', '').strip()
    account_email = request.POST.get('account_email', '').strip()
    
    if not access_token or not account_email:
        logger.warning(f"Attempted to connect Dropbox with missing fields for customer {customer.name}")
        messages.error(request, "Access token and email are required")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    try:
        with transaction.atomic():
            # Delete existing connection if present
            DropboxConnection.objects.filter(customer=customer).delete()
            
            # Create new connection
            connection = DropboxConnection(
                customer=customer,
                account_email=account_email,
            )
            connection.access_token = access_token  # Uses setter for encryption
            connection.save()
        
        logger.info(f"Connected Dropbox for customer {customer.name}")
        messages.success(request, f"Dropbox account ({account_email}) connected successfully")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    except Exception as e:
        logger.error(f"Error connecting Dropbox: {str(e)}")
        messages.error(request, f"Error connecting Dropbox: {str(e)}")
        return redirect('migration:dashboard', customer_slug=customer_slug)


@login_required
@require_http_methods(['POST'])
def connect_sharepoint(request, customer_slug):
    """
    Connect SharePoint for a customer.
    
    Expected POST data:
    - tenant_id: Azure AD tenant ID
    - client_id: Application/client ID
    - client_secret: Application client secret
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    tenant_id = request.POST.get('tenant_id', '').strip()
    client_id = request.POST.get('client_id', '').strip()
    client_secret = request.POST.get('client_secret', '').strip()
    
    if not tenant_id or not client_id or not client_secret:
        logger.warning(f"Attempted to connect SharePoint with missing fields for customer {customer.name}")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    try:
        with transaction.atomic():
            # Delete existing connection if present
            SharePointConnection.objects.filter(customer=customer).delete()
            
            # Create new connection
            connection = SharePointConnection(
                customer=customer,
                tenant_id=tenant_id,
                client_id=client_id,
            )
            connection.client_secret = client_secret  # Uses setter for encryption
            connection.save()
        
        logger.info(f"Connected SharePoint for customer {customer.name}")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    except Exception as e:
        logger.error(f"Error connecting SharePoint: {str(e)}")
        return redirect('migration:dashboard', customer_slug=customer_slug)


@login_required
@require_http_methods(['POST'])
def start_index(request, customer_slug):
    """
    Start indexing Dropbox files for a customer.
    
    Queues the index_dropbox_files task.
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # Verify Dropbox connection exists
    if not hasattr(customer, 'dropbox_connection'):
        logger.warning(f"Attempt to index without Dropbox connection for customer {customer.name}")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    try:
        # Queue the indexing task
        async_task('migration.tasks.index_dropbox_files', customer.id)
        logger.info(f"Started indexing for customer {customer.name}")
    except Exception as e:
        logger.error(f"Error starting index: {str(e)}")
    
    return redirect('migration:dashboard', customer_slug=customer_slug)


@login_required
@require_http_methods(['POST'])
def start_migration(request, customer_slug):
    """
    Start migration for all pending tasks of a customer.
    
    Queues migrate_file task for each pending MigrationTask.
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # Verify both connections exist
    if not hasattr(customer, 'dropbox_connection'):
        logger.warning(f"Attempt to migrate without Dropbox connection for customer {customer.name}")
        messages.error(request, "Dropbox connection is required to start migration.")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    if not hasattr(customer, 'sharepoint_connection'):
        logger.warning(f"Attempt to migrate without SharePoint connection for customer {customer.name}")
        messages.error(request, "SharePoint connection is required to start migration.")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    if not hasattr(customer, 'sharepoint_connection'):
        logger.warning(f"Attempt to migrate without SharePoint connection for customer {customer.name}")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    try:
        # Get all pending tasks
        pending_tasks = MigrationTask.objects.filter(customer=customer, status='pending')
        
        task_count = 0
        for task in pending_tasks:
            async_task('migration.tasks.migrate_file', task.id)
            task_count += 1
        
        logger.info(f"Started migration for {task_count} tasks for customer {customer.name}")
    except Exception as e:
        logger.error(f"Error starting migration: {str(e)}")
    
    return redirect('migration:dashboard', customer_slug=customer_slug)


@login_required
@require_http_methods(['POST'])
def retry_failed(request, customer_slug):
    """
    Retry all failed tasks for a customer.
    
    Calls the retry_failed_tasks task.
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    max_attempts = int(request.POST.get('max_attempts', 3))
    
    try:
        async_task('migration.tasks.retry_failed_tasks', customer.id, max_attempts)
        logger.info(f"Started retry for failed tasks for customer {customer.name}")
    except Exception as e:
        logger.error(f"Error starting retry: {str(e)}")
    
    return redirect('migration:dashboard', customer_slug=customer_slug)


@login_required
def list_customers(request):
    """List all customers."""
    customers = Customer.objects.all()
    context = {
        'customers': customers,
    }
    return render(request, 'migration/customer_list.html', context)


@login_required
def create_migration_tasks(request, customer_slug):
    """
    Create migration tasks from indexed files.
    
    POST data:
    - exclude_folders: Whether to exclude folders (checked=true)
    - sharepoint_base_path: Base path in SharePoint for uploads
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    # Check if both connections are configured
    if not hasattr(customer, 'dropbox_connection'):
        messages.error(request, "Please connect Dropbox before creating migration tasks.")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    if not hasattr(customer, 'sharepoint_connection'):
        messages.error(request, "Please connect SharePoint before creating migration tasks.")
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    if request.method == 'POST':
        exclude_folders = 'exclude_folders' in request.POST
        sharepoint_base_path = request.POST.get('sharepoint_base_path', '/').strip()
        
        try:
            # Get all Dropbox files for this customer
            files = DropboxFile.objects.filter(customer=customer, is_folder=not exclude_folders)
            
            task_count = 0
            with transaction.atomic():
                for file in files:
                    # Calculate SharePoint path
                    sp_path = sharepoint_base_path.rstrip('/') + file.path
                    
                    # Create migration task
                    MigrationTask.objects.get_or_create(
                        customer=customer,
                        file=file,
                        defaults={
                            'sharepoint_path': sp_path,
                            'status': 'pending',
                        }
                    )
                    task_count += 1
            
            logger.info(f"Created {task_count} migration tasks for customer {customer.name}")
        except Exception as e:
            logger.error(f"Error creating migration tasks: {str(e)}")
        
        return redirect('migration:dashboard', customer_slug=customer_slug)
    
    context = {
        'customer': customer,
    }
    return render(request, 'migration/create_tasks.html', context)


@login_required
def connect_sharepoint_step1(request, customer_slug):
    """
    Step 1: Collect SharePoint Azure AD credentials.
    
    GET: Display credential form
    POST: Validate credentials and proceed to step 2
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    
    if request.method == 'POST':
        tenant_id = request.POST.get('tenant_id', '').strip()
        client_id = request.POST.get('client_id', '').strip()
        client_secret = request.POST.get('client_secret', '').strip()
        
        if not tenant_id or not client_id or not client_secret:
            messages.error(request, "All credential fields are required")
            return render(request, 'migration/connect_sharepoint_step1.html', {
                'customer': customer,
                'step': 1,
            })
        
        try:
            # Validate credentials with Azure AD
            is_valid, error = SharePointConnectionHelper.validate_credentials(
                tenant_id, client_id, client_secret
            )
            
            if not is_valid:
                messages.error(request, f"Invalid credentials: {error}")
                return render(request, 'migration/connect_sharepoint_step1.html', {
                    'customer': customer,
                    'step': 1,
                })
            
            # Store credentials in session for next steps
            session_key = f'sp_creds_{customer.slug}'
            request.session[session_key] = {
                'tenant_id': tenant_id,
                'client_id': client_id,
                'client_secret': client_secret,
            }
            request.session.modified = True
            
            messages.success(request, "Credentials validated successfully. Select your SharePoint site.")
            return redirect('migration:connect_sharepoint_step2', customer_slug=customer_slug)
            
        except Exception as e:
            logger.error(f"Error validating SharePoint credentials: {str(e)}")
            messages.error(request, f"Error validating credentials: {str(e)}")
            return render(request, 'migration/connect_sharepoint_step1.html', {
                'customer': customer,
                'step': 1,
            })
    
    context = {
        'customer': customer,
        'step': 1,
    }
    return render(request, 'migration/connect_sharepoint_step1.html', context)


@login_required
def connect_sharepoint_step2(request, customer_slug):
    """
    Step 2: Select SharePoint site.
    
    GET: Display available SharePoint sites
    POST: Store selected site and proceed to step 3
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    session_key = f'sp_creds_{customer.slug}'
    
    # Check if credentials are in session
    creds = request.session.get(session_key)
    if not creds:
        messages.error(request, "Session expired. Please start the SharePoint connection process again.")
        return redirect('migration:connect_sharepoint_step1', customer_slug=customer_slug)
    
    if request.method == 'POST':
        site_id = request.POST.get('site_id', '').strip()
        site_url = request.POST.get('site_url', '').strip()
        
        if not site_id or not site_url:
            messages.error(request, "Please select a SharePoint site")
            return redirect('migration:connect_sharepoint_step2', customer_slug=customer_slug)
        
        try:
            # Store site selection in session for step 3
            creds['site_id'] = site_id
            creds['site_url'] = site_url
            request.session[session_key] = creds
            request.session.modified = True
            
            messages.success(request, "Site selected. Now select your document library.")
            return redirect('migration:connect_sharepoint_step3', customer_slug=customer_slug)
            
        except Exception as e:
            logger.error(f"Error selecting SharePoint site: {str(e)}")
            messages.error(request, f"Error selecting site: {str(e)}")
            return redirect('migration:connect_sharepoint_step2', customer_slug=customer_slug)
    
    try:
        # Fetch available sites
        access_token = SharePointConnectionHelper.get_access_token(
            creds['tenant_id'],
            creds['client_id'],
            creds['client_secret']
        )
        sites = SharePointConnectionHelper.get_sites_list(access_token)
        
        context = {
            'customer': customer,
            'step': 2,
            'sites': sites,
        }
        return render(request, 'migration/connect_sharepoint_step2.html', context)
        
    except Exception as e:
        logger.error(f"Error fetching SharePoint sites: {str(e)}")
        messages.error(request, f"Error fetching sites: {str(e)}")
        return redirect('migration:connect_sharepoint_step1', customer_slug=customer_slug)


@login_required
def connect_sharepoint_step3(request, customer_slug):
    """
    Step 3: Select document library (drive) and complete connection.
    
    GET: Display available drives in selected site
    POST: Create SharePointConnection and redirect to dashboard
    """
    customer = get_object_or_404(Customer, slug=customer_slug)
    session_key = f'sp_creds_{customer.slug}'
    
    # Check if session data is complete
    creds = request.session.get(session_key)
    if not creds or 'site_id' not in creds:
        messages.error(request, "Session expired. Please start the SharePoint connection process again.")
        return redirect('migration:connect_sharepoint_step1', customer_slug=customer_slug)
    
    if request.method == 'POST':
        drive_id = request.POST.get('drive_id', '').strip()
        drive_name = request.POST.get('drive_name', '').strip()
        
        if not drive_id or not drive_name:
            messages.error(request, "Please select a document library")
            return redirect('migration:connect_sharepoint_step3', customer_slug=customer_slug)
        
        try:
            with transaction.atomic():
                # Delete existing connection if it exists
                SharePointConnection.objects.filter(customer=customer).delete()
                
                # Create new SharePoint connection
                connection = SharePointConnection.objects.create(
                    customer=customer,
                    tenant_id=creds['tenant_id'],
                    client_id=creds['client_id'],
                    client_secret=creds['client_secret'],
                    site_url=creds['site_url'],
                    drive_id=drive_id,
                )
            
            # Clear session
            del request.session[session_key]
            request.session.modified = True
            
            logger.info(f"Created SharePoint connection for customer {customer.name}")
            messages.success(request, f"SharePoint connection to '{drive_name}' established successfully!")
            return redirect('migration:dashboard', customer_slug=customer_slug)
            
        except Exception as e:
            logger.error(f"Error creating SharePoint connection: {str(e)}")
            messages.error(request, f"Error creating connection: {str(e)}")
            return redirect('migration:connect_sharepoint_step3', customer_slug=customer_slug)
    
    try:
        # Fetch available drives
        access_token = SharePointConnectionHelper.get_access_token(
            creds['tenant_id'],
            creds['client_id'],
            creds['client_secret']
        )
        drives = SharePointConnectionHelper.get_drives(access_token, creds['site_id'])
        
        context = {
            'customer': customer,
            'step': 3,
            'drives': drives,
        }
        return render(request, 'migration/connect_sharepoint_step3.html', context)
        
    except Exception as e:
        logger.error(f"Error fetching document libraries: {str(e)}")
        messages.error(request, f"Error fetching document libraries: {str(e)}")
        return redirect('migration:connect_sharepoint_step1', customer_slug=customer_slug)
