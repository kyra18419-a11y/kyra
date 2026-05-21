"""Networks resource."""

from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from kyra.client.client import KyraClient


class NetworksResource:
    """API resource for managing networks."""
    
    def __init__(self, client: "KyraClient"):
        self._client = client
        self._base_path = "/api/v1/networks"
    
    def list(self, skip: int = 0, limit: int = 100) -> dict:
        """
        List all networks.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            Dict with 'items' list and 'total' count
        """
        return self._client.get(
            self._base_path,
            params={"skip": skip, "limit": limit}
        )
    
    def get(self, network_id: str) -> dict:
        """
        Get an network by ID.
        
        Args:
            network_id: Network ID
            
        Returns:
            Network data
        """
        return self._client.get(f"{self._base_path}/{network_id}")
    
    def create(self, name: str, description: str = None) -> dict:
        """
        Create a new network.
        
        Args:
            name: Network name
            description: Optional description
            
        Returns:
            Created network data
        """
        data = {"name": name}
        if description:
            data["description"] = description
        return self._client.post(self._base_path, json=data)
    
    def update(self, network_id: str, name: str = None, description: str = None) -> dict:
        """
        Update an network.
        
        Args:
            network_id: Network ID
            name: New name (optional)
            description: New description (optional)
            
        Returns:
            Updated network data
        """
        data = {}
        if name is not None:
            data["name"] = name
        if description is not None:
            data["description"] = description
        return self._client.put(f"{self._base_path}/{network_id}", json=data)
    
    def delete(self, network_id: str) -> None:
        """
        Delete an network.
        
        Args:
            network_id: Network ID
        """
        self._client.delete(f"{self._base_path}/{network_id}")




