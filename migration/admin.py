"""Django admin configuration for the migration application."""
from django.contrib import admin
from django.utils.html import format_html
from django_q.tasks import async_task
from migration.models import Customer, DropboxConnection, SharePointConnection, DropboxFile, MigrationTask


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    """Admin for Customer model."""
    
    list_display = ['name', 'slug', 'created_at', 'dropbox_status', 'sharepoint_status']
    list_filter = ['created_at']
    search_fields = ['name', 'slug']
    readonly_fields = ['created_at']
    
    def dropbox_status(self, obj):
        """Show Dropbox connection status."""
        if hasattr(obj, 'dropbox_connection'):
            return format_html('<span style="color: green;">✓ Connected</span>')
        return format_html('<span style="color: red;">✗ Not Connected</span>')
    dropbox_status.short_description = 'Dropbox'
    
    def sharepoint_status(self, obj):
        """Show SharePoint connection status."""
        if hasattr(obj, 'sharepoint_connection'):
            return format_html('<span style="color: green;">✓ Connected</span>')
        return format_html('<span style="color: red;">✗ Not Connected</span>')
    sharepoint_status.short_description = 'SharePoint'


@admin.register(DropboxConnection)
class DropboxConnectionAdmin(admin.ModelAdmin):
    """Admin for DropboxConnection model."""
    
    list_display = ['customer', 'account_email', 'connected_at']
    list_filter = ['connected_at', 'customer']
    search_fields = ['customer__name', 'account_email']
    readonly_fields = ['connected_at']
    raw_id_fields = ['customer']


@admin.register(SharePointConnection)
class SharePointConnectionAdmin(admin.ModelAdmin):
    """Admin for SharePointConnection model."""
    
    list_display = ['customer', 'tenant_id', 'connected_at']
    list_filter = ['connected_at', 'customer']
    search_fields = ['customer__name', 'tenant_id']
    readonly_fields = ['connected_at']
    raw_id_fields = ['customer']


@admin.register(DropboxFile)
class DropboxFileAdmin(admin.ModelAdmin):
    """Admin for DropboxFile model."""
    
    list_display = ['customer', 'path', 'is_folder', 'size', 'indexed_at']
    list_filter = ['customer', 'is_folder', 'indexed_at']
    search_fields = ['customer__name', 'path']
    readonly_fields = ['dropbox_id', 'content_hash', 'indexed_at']
    raw_id_fields = ['customer']
    
    def get_queryset(self, request):
        """Optimize queries."""
        qs = super().get_queryset(request)
        return qs.select_related('customer')


@admin.register(MigrationTask)
class MigrationTaskAdmin(admin.ModelAdmin):
    """Admin for MigrationTask model."""
    
    list_display = ['customer', 'file_path', 'status', 'attempts', 'updated_at', 'retry_action']
    list_filter = ['customer', 'status', 'updated_at', 'attempts']
    search_fields = ['customer__name', 'file__path', 'sharepoint_path']
    readonly_fields = ['customer', 'file', 'attempts', 'updated_at', 'created_at', 'last_error']
    raw_id_fields = ['customer', 'file']
    
    actions = ['retry_failed_tasks']
    
    def file_path(self, obj):
        """Display the file path."""
        return obj.file.path
    file_path.short_description = 'File Path'
    
    def retry_action(self, obj):
        """Show retry button for failed tasks."""
        if obj.status == 'failed' and obj.attempts < 3:
            return format_html(
                '<a class="button" href="#" onclick="retryTask({});">Retry</a>',
                obj.id
            )
        return '-'
    retry_action.short_description = 'Actions'
    
    def retry_failed_tasks(self, request, queryset):
        """Admin action to retry failed tasks."""
        for task in queryset.filter(status='failed', attempts__lt=3):
            task.status = 'pending'
            task.last_error = ''
            task.save()
            async_task('migration.tasks.migrate_file', task.id)
        
        self.message_user(request, f"{queryset.count()} tasks queued for retry.")
    retry_failed_tasks.short_description = "Retry failed tasks"
    
    def get_queryset(self, request):
        """Optimize queries."""
        qs = super().get_queryset(request)
        return qs.select_related('customer', 'file')
