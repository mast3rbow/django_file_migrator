"""Helper utilities for SharePoint connection setup."""
from msal import ConfidentialClientApplication
import requests
import logging

logger = logging.getLogger(__name__)


class SharePointConnectionHelper:
    """Helper class for setting up SharePoint connections."""
    
    @staticmethod
    def validate_credentials(tenant_id, client_id, client_secret):
        """
        Validate SharePoint credentials before saving.
        
        Args:
            tenant_id: Azure AD tenant ID
            client_id: Application (client) ID
            client_secret: Client secret value
            
        Returns:
            tuple: (is_valid, error_message)
        """
        try:
            authority = f"https://login.microsoftonline.com/{tenant_id}"
            
            app = ConfidentialClientApplication(
                client_id=client_id,
                client_credential=client_secret,
                authority=authority,
            )
            
            scopes = ["https://graph.microsoft.com/.default"]
            result = app.acquire_token_for_client(scopes=scopes)
            
            if "access_token" not in result:
                error = result.get('error_description', 'Unknown error')
                return False, f"Authentication failed: {error}"
            
            return True, None
        
        except Exception as e:
            return False, str(e)
    
    @staticmethod
    def get_access_token(tenant_id, client_id, client_secret):
        """
        Get a valid access token from Azure AD.
        
        Args:
            tenant_id: Azure AD tenant ID
            client_id: Application (client) ID
            client_secret: Client secret value
            
        Returns:
            str: Access token
            
        Raises:
            Exception: If authentication fails
        """
        authority = f"https://login.microsoftonline.com/{tenant_id}"
        
        app = ConfidentialClientApplication(
            client_id=client_id,
            client_credential=client_secret,
            authority=authority,
        )
        
        scopes = ["https://graph.microsoft.com/.default"]
        result = app.acquire_token_for_client(scopes=scopes)
        
        if "access_token" not in result:
            error = result.get('error_description', 'Unknown error')
            raise Exception(f"Authentication failed: {error}")
        
        return result["access_token"]
    
    @staticmethod
    def get_sites_list(access_token):
        """
        Get list of accessible SharePoint sites.
        
        Args:
            access_token: Valid Microsoft Graph access token
            
        Returns:
            list: Available SharePoint sites
            
        Raises:
            Exception: If request fails
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        
        response = requests.get(
            "https://graph.microsoft.com/v1.0/sites?search=*",
            headers=headers,
        )
        
        if response.status_code != 200:
            raise Exception(f"Failed to fetch sites: {response.text}")
        
        return response.json().get("value", [])
    
    @staticmethod
    def get_drives(access_token, site_id):
        """
        Get list of drives (document libraries) in a SharePoint site.
        
        Args:
            access_token: Valid Microsoft Graph access token
            site_id: SharePoint site ID
            
        Returns:
            list: Available drives in the site
            
        Raises:
            Exception: If request fails
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        
        response = requests.get(
            f"https://graph.microsoft.com/v1.0/sites/{site_id}/drives",
            headers=headers,
        )
        
        if response.status_code != 200:
            raise Exception(f"Failed to fetch drives: {response.text}")
        
        return response.json().get("value", [])
