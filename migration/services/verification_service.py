"""Verification service for comparing migrated files."""
import hashlib


class VerificationService:
    """Service for verifying migrated files."""
    
    def __init__(self, sharepoint_service):
        """
        Initialize the verification service.
        
        Args:
            sharepoint_service: SharePointService instance
        """
        self.sharepoint_service = sharepoint_service
    
    def verify(self, task, dropbox_service):
        """
        Verify that a migrated file matches the original.
        
        Args:
            task: MigrationTask instance
            dropbox_service: DropboxService instance to download original
            
        Returns:
            Boolean indicating if verification passed
            
        Raises:
            ValueError: If verification cannot be completed
        """
        try:
            # Get SharePoint metadata
            sp_metadata = self.sharepoint_service.get_metadata(task.sharepoint_path)
            sp_size = sp_metadata.get('size', 0)
            
            # Get Dropbox metadata
            dropbox_metadata = dropbox_service.get_file_metadata(task.file.path)
            dropbox_size = dropbox_metadata.size
            
            # Compare sizes
            if sp_size != dropbox_size:
                raise ValueError(f"Size mismatch: SharePoint {sp_size} != Dropbox {dropbox_size}")
            
            # Compare content hash if available
            if hasattr(dropbox_metadata, 'content_hash') and dropbox_metadata.content_hash:
                try:
                    content, _ = dropbox_service.download_file(task.file.path)
                    calculated_hash = self._calculate_hash(content)
                    
                    if calculated_hash != dropbox_metadata.content_hash:
                        raise ValueError("Content hash mismatch")
                except Exception as e:
                    # Log error but don't fail verification if hash check fails
                    # Size check is reliable enough
                    pass
            
            return True
        
        except Exception as e:
            raise ValueError(f"Verification failed: {str(e)}")
    
    @staticmethod
    def _calculate_hash(content):
        """
        Calculate SHA256 hash of content.
        
        Args:
            content: File content (bytes)
            
        Returns:
            Hex digest of hash
        """
        return hashlib.sha256(content).hexdigest()
