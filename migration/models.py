from django.db import models
from django.utils import timezone
from cryptography.fernet import Fernet
import os
import base64


class Customer(models.Model):
    """Represents a customer/tenant for file migration."""
    
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name


class DropboxConnection(models.Model):
    """Customer-specific Dropbox authentication."""
    
    customer = models.OneToOneField(Customer, on_delete=models.CASCADE, related_name='dropbox_connection')
    _access_token = models.TextField()  # Encrypted
    account_email = models.EmailField()
    connected_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-connected_at']
    
    def __str__(self):
        return f"Dropbox - {self.customer.name}"
    
    @property
    def access_token(self):
        """Decrypt and return the access token."""
        return self._decrypt(self._access_token)
    
    @access_token.setter
    def access_token(self, value):
        """Encrypt and store the access token."""
        self._access_token = self._encrypt(value)
    
    @staticmethod
    def _encrypt(value):
        """Encrypt a value using Fernet."""
        key = base64.urlsafe_b64encode(os.environ.get('ENCRYPTION_KEY', '00000000000000000000000000000000').encode().ljust(32)[:32])
        cipher = Fernet(key)
        return cipher.encrypt(value.encode()).decode()
    
    @staticmethod
    def _decrypt(value):
        """Decrypt a value using Fernet."""
        key = base64.urlsafe_b64encode(os.environ.get('ENCRYPTION_KEY', '00000000000000000000000000000000').encode().ljust(32)[:32])
        cipher = Fernet(key)
        return cipher.decrypt(value.encode()).decode()


class SharePointConnection(models.Model):
    """Customer-specific SharePoint Online authentication."""
    
    customer = models.OneToOneField(Customer, on_delete=models.CASCADE, related_name='sharepoint_connection')
    tenant_id = models.CharField(max_length=255, help_text="Azure AD Tenant ID")
    client_id = models.CharField(max_length=255, help_text="Azure AD Application (Client) ID")
    _client_secret = models.TextField(help_text="Client Secret (encrypted)")  # Encrypted
    site_url = models.URLField(blank=True, help_text="SharePoint site URL")
    drive_id = models.CharField(max_length=255, blank=True, help_text="Document library ID")
    connected_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-connected_at']
    
    def __str__(self):
        return f"SharePoint - {self.customer.name}"
    
    @property
    def client_secret(self):
        """Decrypt and return the client secret."""
        return self._decrypt(self._client_secret)
    
    @client_secret.setter
    def client_secret(self, value):
        """Encrypt and store the client secret."""
        self._client_secret = self._encrypt(value)
    
    @staticmethod
    def _encrypt(value):
        """Encrypt a value using Fernet."""
        key = base64.urlsafe_b64encode(os.environ.get('ENCRYPTION_KEY', '00000000000000000000000000000000').encode().ljust(32)[:32])
        cipher = Fernet(key)
        return cipher.encrypt(value.encode()).decode()
    
    @staticmethod
    def _decrypt(value):
        """Decrypt a value using Fernet."""
        key = base64.urlsafe_b64encode(os.environ.get('ENCRYPTION_KEY', '00000000000000000000000000000000').encode().ljust(32)[:32])
        cipher = Fernet(key)
        return cipher.decrypt(value.encode()).decode()


class DropboxFile(models.Model):
    """Metadata-only index of Dropbox files for a customer."""
    
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='dropbox_files')
    dropbox_id = models.CharField(max_length=255)
    path = models.TextField()
    is_folder = models.BooleanField(default=False)
    size = models.BigIntegerField(default=0)
    content_hash = models.CharField(max_length=255, blank=True)
    modified_at = models.DateTimeField()
    indexed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = [['customer', 'dropbox_id']]
        ordering = ['-indexed_at']
        indexes = [
            models.Index(fields=['customer', 'path']),
            models.Index(fields=['customer', 'is_folder']),
        ]
    
    def __str__(self):
        return f"{self.customer.name} - {self.path}"


class MigrationTask(models.Model):
    """Represents a single file migration task for a customer."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('verified', 'Verified'),
    ]
    
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='migration_tasks')
    file = models.ForeignKey(DropboxFile, on_delete=models.CASCADE, related_name='migration_tasks')
    sharepoint_path = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    attempts = models.IntegerField(default=0)
    last_error = models.TextField(blank=True)
    
    # Progress tracking for streaming migrations
    progress_bytes = models.BigIntegerField(default=0)  # Bytes uploaded so far
    total_bytes = models.BigIntegerField(default=0)     # Total file size (cached for progress %)
    
    # Verification fields
    verified_hash = models.CharField(max_length=256, blank=True)  # SHA256 hash from SharePoint
    source_hash = models.CharField(max_length=256, blank=True)    # SHA256 hash from Dropbox
    
    # Timestamps
    started_at = models.DateTimeField(null=True, blank=True)      # When upload started
    uploaded_at = models.DateTimeField(null=True, blank=True)     # When upload completed
    verified_at = models.DateTimeField(null=True, blank=True)     # When verification completed
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', 'status']),
            models.Index(fields=['customer', 'file']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.customer.name} - {self.file.path} -> {self.sharepoint_path} ({self.status})"
    
    @property
    def progress_percent(self):
        """Calculate progress percentage."""
        if self.total_bytes == 0:
            return 0
        return int((self.progress_bytes / self.total_bytes) * 100)
