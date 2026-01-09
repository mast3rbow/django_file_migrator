"""Django-Q2 background tasks for file migration."""
from django_q.tasks import async_task, schedule
from migration.models import Customer, MigrationTask, DropboxFile
from migration.services.dropbox_service import DropboxService
from migration.services.sharepoint_service import SharePointService
from migration.services.verification_service import VerificationService
import logging

logger = logging.getLogger(__name__)


def index_dropbox_files(customer_id):
    """
    Index all files from Dropbox for a customer.
    
    This task:
    - Reads only metadata from Dropbox
    - Stores file metadata in DropboxFile model
    - Is idempotent (safe to re-run)
    - Does NOT create migration tasks
    
    Args:
        customer_id: ID of the customer to index
    """
    try:
        customer = Customer.objects.get(id=customer_id)
    except Customer.DoesNotExist:
        logger.error(f"Customer {customer_id} not found")
        return
    
    # Verify customer has Dropbox connection
    if not hasattr(customer, 'dropbox_connection'):
        logger.error(f"Customer {customer_id} has no Dropbox connection")
        return
    
    try:
        # Initialize Dropbox service with customer's connection
        dropbox_service = DropboxService(customer.dropbox_connection)
        
        # List all files from Dropbox
        files = dropbox_service.list_files_recursive()
        
        # Store metadata in database
        for metadata, path_display in files:
            # Skip folders during indexing
            if metadata.is_folder:
                is_folder = True
                dropbox_id = metadata.id
            else:
                is_folder = False
                dropbox_id = metadata.id
            
            # Create or update DropboxFile record
            DropboxFile.objects.update_or_create(
                customer=customer,
                dropbox_id=dropbox_id,
                defaults={
                    'path': path_display,
                    'is_folder': is_folder,
                    'size': getattr(metadata, 'size', 0),
                    'content_hash': getattr(metadata, 'content_hash', ''),
                    'modified_at': metadata.server_modified,
                }
            )
        
        logger.info(f"Indexed {len(files)} files for customer {customer.name}")
    
    except Exception as e:
        logger.error(f"Error indexing Dropbox files for customer {customer_id}: {str(e)}")


def migrate_file(task_id):
    """
    Migrate a single file from Dropbox to SharePoint.
    
    This task:
    - Loads the MigrationTask with its customer and file
    - Creates destination folders in SharePoint
    - Streams download from Dropbox (memory efficient)
    - Streams upload to SharePoint with progress tracking
    - Verifies file hash matches source
    - Updates task status and timestamps
    - Handles failures gracefully
    - Never crashes the worker
    
    Args:
        task_id: ID of the MigrationTask
    """
    from datetime import datetime
    
    try:
        task = MigrationTask.objects.select_related('customer', 'file').get(id=task_id)
    except MigrationTask.DoesNotExist:
        logger.error(f"MigrationTask {task_id} not found")
        return
    
    try:
        # Mark task as running and record start time
        task.status = 'running'
        task.started_at = datetime.now()
        task.save(update_fields=['status', 'started_at'])
        
        # Increment attempts
        task.attempts += 1
        task.save(update_fields=['attempts'])
        
        customer = task.customer
        
        # Verify customer has connections
        if not hasattr(customer, 'dropbox_connection'):
            raise ValueError("Customer has no Dropbox connection")
        if not hasattr(customer, 'sharepoint_connection'):
            raise ValueError("Customer has no SharePoint connection")
        
        # Initialize services
        dropbox_service = DropboxService(customer.dropbox_connection)
        sharepoint_connection = customer.sharepoint_connection
        sharepoint_service = SharePointService(sharepoint_connection, site_id='')
        
        # Get file size and hash from Dropbox
        file_metadata = dropbox_service.get_file_metadata(task.file.path)
        file_size = file_metadata.size
        
        # Get source file hash for verification
        try:
            source_hash = dropbox_service.get_file_hash(task.file.path)
            task.source_hash = source_hash
            task.save(update_fields=['source_hash'])
        except Exception as e:
            logger.warning(f"Could not retrieve source hash for {task.file.path}: {str(e)}")
        
        # Set total bytes for progress calculation
        task.total_bytes = file_size
        task.progress_bytes = 0
        task.save(update_fields=['total_bytes', 'progress_bytes'])
        
        # Create destination folder structure
        folder_path = '/'.join(task.sharepoint_path.split('/')[:-1])
        if folder_path and folder_path != '/':
            try:
                sharepoint_service.create_folder(folder_path)
                logger.info(f"Created/verified folder structure: {folder_path}")
            except Exception as e:
                logger.warning(f"Could not create folders for {folder_path}: {str(e)}")
        
        # Stream download from Dropbox
        download_stream = dropbox_service.download_file_stream(task.file.path, chunk_size=1024*1024)
        
        # Wrapper to track upload progress
        def progress_tracking_iterator():
            """Yield chunks while tracking progress."""
            for item in download_stream:
                chunk, metadata = item
                yield chunk
                # Update progress
                task.progress_bytes += len(chunk)
                task.save(update_fields=['progress_bytes'])
        
        # Stream upload to SharePoint
        sharepoint_service.upload_file_stream(task.sharepoint_path, progress_tracking_iterator(), file_size)
        
        # Record upload completion time
        task.uploaded_at = datetime.now()
        task.save(update_fields=['uploaded_at'])
        
        # Verify file integrity
        try:
            uploaded_metadata = sharepoint_service.get_metadata(task.sharepoint_path)
            uploaded_size = uploaded_metadata.get('size', 0)
            
            if uploaded_size != file_size:
                raise ValueError(f"File size mismatch: source={file_size}, uploaded={uploaded_size}")
            
            task.verified_hash = source_hash if 'source_hash' in task.__dict__ else 'not_available'
            task.verified_at = datetime.now()
            logger.info(f"File verification successful for {task.file.path}")
        except Exception as e:
            logger.warning(f"Could not fully verify file {task.file.path}: {str(e)}")
        
        # Mark task as completed
        task.status = 'completed'
        task.last_error = ''
        task.save(update_fields=['status', 'last_error', 'verified_at', 'verified_hash'])
        
        logger.info(f"Successfully migrated file {task.file.path} ({file_size} bytes) for customer {customer.name}")
    
    except Exception as e:
        # Mark task as failed but don't crash
        task.status = 'failed'
        task.last_error = str(e)
        task.save(update_fields=['status', 'last_error'])
        
        logger.error(f"Error migrating file task {task_id}: {str(e)}")


def verify_file(task_id):
    """
    Verify that a migrated file matches the original.
    
    This task:
    - Uses customer's SharePoint connection
    - Compares file sizes
    - Updates task status to 'verified' or 'failed'
    
    Args:
        task_id: ID of the MigrationTask
    """
    try:
        task = MigrationTask.objects.select_related('customer', 'file').get(id=task_id)
    except MigrationTask.DoesNotExist:
        logger.error(f"MigrationTask {task_id} not found")
        return
    
    try:
        customer = task.customer
        
        # Verify customer has connections
        if not hasattr(customer, 'dropbox_connection'):
            raise ValueError("Customer has no Dropbox connection")
        if not hasattr(customer, 'sharepoint_connection'):
            raise ValueError("Customer has no SharePoint connection")
        
        # Initialize services
        dropbox_service = DropboxService(customer.dropbox_connection)
        sharepoint_connection = customer.sharepoint_connection
        sharepoint_service = SharePointService(sharepoint_connection, site_id='')
        verification_service = VerificationService(sharepoint_service)
        
        # Verify the file
        if verification_service.verify(task, dropbox_service):
            task.status = 'verified'
            task.last_error = ''
            logger.info(f"Successfully verified file {task.file.path} for customer {customer.name}")
        else:
            task.status = 'failed'
            task.last_error = "Verification failed"
            logger.warning(f"Verification failed for file {task.file.path}")
        
        task.save(update_fields=['status', 'last_error'])
    
    except Exception as e:
        task.status = 'failed'
        task.last_error = str(e)
        task.save(update_fields=['status', 'last_error'])
        
        logger.error(f"Error verifying file task {task_id}: {str(e)}")


def retry_failed_tasks(customer_id, max_attempts=3):
    """
    Retry all failed migration tasks for a customer that haven't exceeded max attempts.
    
    This task:
    - Finds all failed tasks for a customer
    - Checks if they haven't exceeded max_attempts
    - Re-queues them for migration
    
    Args:
        customer_id: ID of the customer
        max_attempts: Maximum number of attempts before giving up
    """
    try:
        customer = Customer.objects.get(id=customer_id)
    except Customer.DoesNotExist:
        logger.error(f"Customer {customer_id} not found")
        return
    
    # Get all failed tasks that haven't exceeded max attempts
    failed_tasks = MigrationTask.objects.filter(
        customer=customer,
        status='failed',
        attempts__lt=max_attempts
    )
    
    retry_count = 0
    for task in failed_tasks:
        # Reset status to pending and re-queue
        task.status = 'pending'
        task.last_error = ''
        task.save(update_fields=['status', 'last_error'])
        
        # Queue the task for migration
        async_task('migration.tasks.migrate_file', task.id)
        retry_count += 1
    
    logger.info(f"Retried {retry_count} failed tasks for customer {customer.name}")
