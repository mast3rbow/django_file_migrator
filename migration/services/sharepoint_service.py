"""SharePoint service for file upload and metadata."""
import requests
from msal import PublicClientApplication
import io


class SharePointService:
    """Service for interacting with SharePoint Online for a specific customer."""
    
    GRAPH_ENDPOINT = "https://graph.microsoft.com/v1.0"
    CHUNK_SIZE = 327680  # 320 KB chunks for upload
    
    def __init__(self, sharepoint_connection, site_id):
        """
        Initialize the SharePoint service.
        
        Args:
            sharepoint_connection: SharePointConnection instance for the customer
            site_id: SharePoint site ID
        """
        self.connection = sharepoint_connection
        self.site_id = site_id
        self.access_token = self._get_access_token()
    
    def _get_access_token(self):
        """Get an access token for SharePoint Graph API."""
        authority = f"https://login.microsoftonline.com/{self.connection.tenant_id}"
        
        app = PublicClientApplication(
            client_id=self.connection.client_id,
            authority=authority,
            client_credential=self.connection.client_secret,
        )
        
        try:
            result = app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
            if "access_token" in result:
                return result["access_token"]
            else:
                raise ValueError(f"Failed to acquire token: {result.get('error_description', 'Unknown error')}")
        except Exception as e:
            raise ValueError(f"Authentication failed: {str(e)}")
    
    def upload_file(self, file_path, file_content):
        """
        Upload a file to SharePoint with chunked upload for large files.
        
        Args:
            file_path: Destination path in SharePoint (e.g., "/sites/site/drive/root:/folder/file.txt")
            file_content: File content (bytes)
            
        Returns:
            Response from Graph API
            
        Raises:
            ValueError: If upload fails
        """
        file_path = self._sanitize_path(file_path)
        file_size = len(file_content)
        
        if file_size > self.CHUNK_SIZE:
            return self._upload_large_file(file_path, file_content)
        else:
            return self._upload_small_file(file_path, file_content)
    
    def upload_file_stream(self, file_path, file_stream, file_size):
        """
        Upload a file to SharePoint from a stream.
        
        Args:
            file_path: Destination path in SharePoint
            file_stream: Iterable/generator yielding file chunks
            file_size: Total file size in bytes
            
        Returns:
            Response dict with status
            
        Raises:
            ValueError: If upload fails
        """
        file_path = self._sanitize_path(file_path)
        
        if file_size > self.CHUNK_SIZE:
            return self._upload_large_file_stream(file_path, file_stream, file_size)
        else:
            return self._upload_small_file_stream(file_path, file_stream)
    
    def _upload_small_file(self, file_path, file_content):
        """Upload a small file in a single request."""
        url = f"{self.GRAPH_ENDPOINT}/me/drive/root:{file_path}:/content"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        try:
            response = requests.put(url, data=file_content, headers=headers, timeout=30)
            if response.status_code not in [200, 201]:
                raise ValueError(f"Upload failed: {response.status_code} - {response.text}")
            return response.json()
        except requests.RequestException as e:
            raise ValueError(f"Request failed during upload: {str(e)}")
    
    def _upload_small_file_stream(self, file_path, file_stream):
        """Upload a small file from a stream in a single request."""
        url = f"{self.GRAPH_ENDPOINT}/me/drive/root:{file_path}:/content"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        # Collect all chunks from stream
        file_content = b''
        for chunk in file_stream:
            file_content += chunk
        
        try:
            response = requests.put(url, data=file_content, headers=headers, timeout=30)
            if response.status_code not in [200, 201]:
                raise ValueError(f"Upload failed: {response.status_code} - {response.text}")
            return response.json()
        except requests.RequestException as e:
            raise ValueError(f"Request failed during upload: {str(e)}")
    
    def _upload_large_file(self, file_path, file_content):
        """Upload a large file using chunked upload."""
        upload_url = self._create_upload_session(file_path)
        
        file_size = len(file_content)
        content_stream = io.BytesIO(file_content)
        chunk_num = 0
        
        while content_stream.tell() < file_size:
            chunk = content_stream.read(self.CHUNK_SIZE)
            chunk_num += 1
            
            start_byte = (chunk_num - 1) * self.CHUNK_SIZE
            end_byte = start_byte + len(chunk) - 1
            
            self._upload_chunk(upload_url, chunk, start_byte, end_byte, file_size)
        
        return {"status": "completed"}
    
    def _upload_large_file_stream(self, file_path, file_stream, file_size):
        """Upload a large file using chunked upload from a stream."""
        upload_url = self._create_upload_session(file_path)
        
        chunk_num = 0
        buffer = b''
        bytes_uploaded = 0
        
        for incoming_chunk in file_stream:
            buffer += incoming_chunk
            
            # Upload complete 320KB chunks from buffer
            while len(buffer) >= self.CHUNK_SIZE:
                chunk = buffer[:self.CHUNK_SIZE]
                buffer = buffer[self.CHUNK_SIZE:]
                chunk_num += 1
                
                start_byte = bytes_uploaded
                bytes_uploaded += len(chunk)
                end_byte = bytes_uploaded - 1
                
                self._upload_chunk(upload_url, chunk, start_byte, end_byte, file_size)
        
        # Upload remaining buffered data
        if buffer:
            chunk_num += 1
            start_byte = bytes_uploaded
            bytes_uploaded += len(buffer)
            end_byte = bytes_uploaded - 1
            self._upload_chunk(upload_url, buffer, start_byte, end_byte, file_size)
        
        return {"status": "completed"}
    
    def _create_upload_session(self, file_path):
        """Create an upload session for chunked upload."""
        url = f"{self.GRAPH_ENDPOINT}/me/drive/root:{file_path}:/createUploadSession"
        headers = {"Authorization": f"Bearer {self.access_token}", "Content-Type": "application/json"}
        
        try:
            response = requests.post(url, json={}, headers=headers, timeout=30)
            if response.status_code != 200:
                raise ValueError(f"Failed to create upload session: {response.status_code}")
            return response.json()["uploadUrl"]
        except requests.RequestException as e:
            raise ValueError(f"Failed to create upload session: {str(e)}")
    
    def _upload_chunk(self, upload_url, chunk, start_byte, end_byte, total_size):
        """Upload a single chunk of a file."""
        headers = {
            "Content-Length": str(len(chunk)),
            "Content-Range": f"bytes {start_byte}-{end_byte}/{total_size}",
        }
        
        try:
            response = requests.put(upload_url, data=chunk, headers=headers, timeout=60)
            if response.status_code not in [200, 201, 202]:
                raise ValueError(f"Chunk upload failed: {response.status_code}")
        except requests.RequestException as e:
            raise ValueError(f"Chunk upload failed: {str(e)}")
    
    def create_folder(self, folder_path):
        """
        Create a folder in SharePoint, including all parent folders.
        
        Args:
            folder_path: Path where folder should be created (e.g., "/Documents/Project/Folder")
            
        Returns:
            Folder metadata
            
        Raises:
            ValueError: If folder creation fails
        """
        folder_path = self._sanitize_path(folder_path)
        
        # Split path into parts and create each folder recursively
        parts = [p for p in folder_path.split('/') if p]  # Remove empty strings
        
        url = f"{self.GRAPH_ENDPOINT}/me/drive/root/children"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        current_path = ""
        result = None
        
        try:
            for part in parts:
                current_path = f"{current_path}/{part}"
                
                # Check if folder already exists
                check_url = f"{self.GRAPH_ENDPOINT}/me/drive/root:{current_path}"
                check_response = requests.get(check_url, headers=headers, timeout=30)
                
                if check_response.status_code == 200:
                    # Folder exists, continue
                    result = check_response.json()
                    continue
                
                # Create folder
                parent_path = "/".join(current_path.split('/')[:-1]) or "/"
                create_url = f"{self.GRAPH_ENDPOINT}/me/drive/root:{parent_path}:/children"
                
                body = {
                    "name": part,
                    "folder": {}
                }
                
                response = requests.post(create_url, json=body, headers=headers, timeout=30)
                
                if response.status_code not in [201, 200]:
                    raise ValueError(f"Failed to create folder '{part}' at {parent_path}: {response.status_code} - {response.text}")
                
                result = response.json()
            
            return result
        
        except requests.RequestException as e:
            raise ValueError(f"Request failed during folder creation at {current_path}: {str(e)}")
    
    def get_metadata(self, file_path):
        """
        Get metadata for a file in SharePoint.
        
        Args:
            file_path: Path to file in SharePoint
            
        Returns:
            File metadata
            
        Raises:
            ValueError: If API call fails
        """
        file_path = self._sanitize_path(file_path)
        url = f"{self.GRAPH_ENDPOINT}/me/drive/root:{file_path}"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        try:
            response = requests.get(url, headers=headers, timeout=30)
            if response.status_code != 200:
                raise ValueError(f"Failed to get metadata: {response.status_code}")
            return response.json()
        except requests.RequestException as e:
            raise ValueError(f"Failed to get metadata: {str(e)}")
    
    @staticmethod
    def _sanitize_path(path):
        """
        Sanitize a path for SharePoint.
        
        Args:
            path: Original path
            
        Returns:
            Sanitized path
        """
        # Remove leading slashes
        path = path.lstrip('/')
        # Ensure path starts with /
        if not path.startswith('/'):
            path = '/' + path
        # Replace backslashes with forward slashes
        path = path.replace('\\', '/')
        return path
