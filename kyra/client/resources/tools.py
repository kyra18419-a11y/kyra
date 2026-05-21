"""Tools resource."""

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from kyra.client.client import KyraClient


class ToolsResource:
    """API resource for listing tools."""
    
    def __init__(self, client: "KyraClient"):
        self._client = client
        self._base_path = "/api/v1/tools"
    
    def list(
        self,
        category: str = None,
        is_enabled: bool = None,
        skip: int = 0,
        limit: int = 100
    ) -> dict:
        """
        List available tools.
        
        Args:
            category: Filter by category (optional)
            is_enabled: Filter by enabled status (optional)
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            Dict with 'items' list and 'total' count
        """
        params = {"skip": skip, "limit": limit}
        if category:
            params["category"] = category
        if is_enabled is not None:
            params["is_enabled"] = is_enabled
        return self._client.get(self._base_path, params=params)
    
    def get(self, tool_id: str) -> dict:
        """
        Get a tool by ID.
        
        Args:
            tool_id: Tool ID
            
        Returns:
            Tool data
        """
        return self._client.get(f"{self._base_path}/{tool_id}")




