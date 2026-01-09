"""Dropbox service for file indexing and download."""
import dropbox
from dropbox.exceptions import ApiError


class DropboxService:
    """Service for interacting with Dropbox for a specific customer."""
    
    def __init__(self, dropbox_connection):
        """
        Initialize the Dropbox service.
        
        Args:
            dropbox_connection: DropboxConnection instance for the customer
        """
        self.connection = dropbox_connection
        self.client = dropbox.Dropbox(access_token=dropbox_connection.access_token)
    
    def list_files_recursive(self, path='', exclude_folders=False):
        """
        Recursively list all files in Dropbox for this customer.
        
        Args:
            path: Starting path (empty string for root)
            exclude_folders: If True, only return files
            
        Returns:
            List of tuples: (metadata, path_display)
            
        Raises:
            ApiError: If Dropbox API call fails
        """
        files = []
        
        try:
            for entry in self.client.files_list_folder(path, recursive=True).entries:
                if exclude_folders and isinstance(entry, dropbox.files.FolderMetadata):
                    continue
                files.append((entry, entry.path_display))
        except ApiError as e:
            raise ValueError(f"Failed to list Dropbox files: {str(e)}")
        
        return files
    
    def download_file(self, path):
        """
        Download a file from Dropbox.
        
        Args:
            path: Path to file in Dropbox
            
        Returns:
            Tuple: (content, metadata)
            
        Raises:
            ApiError: If download fails
        """
        try:
            metadata, response = self.client.files_download(path)
            content = response.content
            return content, metadata
        except ApiError as e:
            raise ValueError(f"Failed to download file {path}: {str(e)}")
    
    def download_file_stream(self, path, chunk_size=1024*1024):
        """
        Stream download a file from Dropbox in chunks.
        
        Args:
            path: Path to file in Dropbox
            chunk_size: Size of each chunk in bytes (default 1MB)
            
        Yields:
            Tuple: (chunk, metadata) on first yield, (chunk, None) on subsequent yields
            
        Raises:
            ApiError: If download fails
        """
        try:
            metadata, response = self.client.files_download(path)
            file_size = metadata.size
            bytes_read = 0
            first_chunk = True
            
            for chunk in response.iter_content(chunk_size=chunk_size):
                bytes_read += len(chunk)
                if first_chunk:
                    yield chunk, metadata
                    first_chunk = False
                else:
                    yield chunk, None
        except ApiError as e:
            raise ValueError(f"Failed to stream download file {path}: {str(e)}")
    
    def get_file_metadata(self, path):
        """
        Get metadata for a file without downloading.
        
        Args:
            path: Path to file in Dropbox
            
        Returns:
            File metadata
            
        Raises:
            ApiError: If API call fails
        """
        try:
            return self.client.files_get_metadata(path)
        except ApiError as e:
            raise ValueError(f"Failed to get metadata for {path}: {str(e)}")
    
    def get_file_hash(self, path):
        """
        Get content hash (SHA256) for a file in Dropbox.
        
        Dropbox provides a content hash which is useful for verification.
        Note: This doesn't require downloading the file.
        
        Args:
            path: Path to file in Dropbox
            
        Returns:
            Content hash string (SHA256)
            
        Raises:
            ValueError: If metadata doesn't contain hash
        """
        try:
            metadata = self.get_file_metadata(path)
            return metadata.content_hash
        except (AttributeError, KeyError) as e:
            raise ValueError(f"Failed to get content hash for {path}: {str(e)}")
