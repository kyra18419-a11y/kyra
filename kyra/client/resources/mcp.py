"""MCP server resource for the Kyra client."""

from typing import Any, Dict, List, Optional


class MCPResource:
    """Resource for managing MCP servers."""
    
    def __init__(self, client):
        self._client = client
    
    def list(
        self,
        is_enabled: Optional[bool] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        List MCP servers.
        
        Args:
            is_enabled: Filter by enabled status
            status: Filter by connection status
            skip: Number of items to skip
            limit: Maximum items to return
            
        Returns:
            Dict with 'items' and 'total' keys
        """
        params = {"skip": skip, "limit": limit}
        if is_enabled is not None:
            params["is_enabled"] = str(is_enabled).lower()
        if status:
            params["status"] = status
        
        return self._client._request("GET", "/mcp/", params=params)
    
    def get(self, server_id: str) -> Dict[str, Any]:
        """
        Get an MCP server by ID.
        
        Args:
            server_id: The server ID
            
        Returns:
            MCP server data
        """
        return self._client._request("GET", f"/mcp/{server_id}")
    
    def create(
        self,
        name: str,
        server_type: str = "sse",
        url: Optional[str] = None,
        command: Optional[str] = None,
        args: Optional[List[str]] = None,
        description: Optional[str] = None,
        auto_connect: bool = True,
        timeout_seconds: int = 30,
        env: Optional[Dict[str, str]] = None,
        auth_type: Optional[str] = None,
        auth_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Create a new MCP server.
        
        Args:
            name: Server name
            server_type: Connection type (stdio, sse, http, websocket)
            url: Server URL (for sse/http/websocket)
            command: Command to run (for stdio)
            args: Command arguments (for stdio)
            description: Optional description
            auto_connect: Auto-connect on startup
            timeout_seconds: Connection timeout
            env: Environment variables (for stdio)
            auth_type: Authentication type
            auth_config: Authentication configuration
            
        Returns:
            Created MCP server data
        """
        data = {
            "name": name,
            "server_type": server_type,
            "auto_connect": auto_connect,
            "timeout_seconds": timeout_seconds,
        }
        
        if url:
            data["url"] = url
        if command:
            data["command"] = command
        if args:
            data["args"] = args
        if description:
            data["description"] = description
        if env:
            data["env"] = env
        if auth_type:
            data["auth_type"] = auth_type
        if auth_config:
            data["auth_config"] = auth_config
        
        return self._client._request("POST", "/mcp/", json=data)
    
    def update(
        self,
        server_id: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Update an MCP server.
        
        Args:
            server_id: The server ID
            **kwargs: Fields to update
            
        Returns:
            Updated MCP server data
        """
        return self._client._request("PUT", f"/mcp/{server_id}", json=kwargs)
    
    def delete(self, server_id: str) -> None:
        """
        Delete an MCP server.
        
        Args:
            server_id: The server ID
        """
        self._client._request("DELETE", f"/mcp/{server_id}")
    
    def connect(self, server_id: str) -> Dict[str, Any]:
        """
        Connect to an MCP server.
        
        Args:
            server_id: The server ID
            
        Returns:
            Connection status
        """
        return self._client._request("POST", f"/mcp/{server_id}/connect")
    
    def disconnect(self, server_id: str) -> Dict[str, Any]:
        """
        Disconnect from an MCP server.
        
        Args:
            server_id: The server ID
            
        Returns:
            Connection status
        """
        return self._client._request("POST", f"/mcp/{server_id}/disconnect")
    
    def refresh(self, server_id: str) -> Dict[str, Any]:
        """
        Refresh capabilities from an MCP server.
        
        Args:
            server_id: The server ID
            
        Returns:
            Connection status with updated capabilities
        """
        return self._client._request("POST", f"/mcp/{server_id}/refresh")
    
    def get_tools(self, server_id: str) -> Dict[str, Any]:
        """
        Get tools from an MCP server.
        
        Args:
            server_id: The server ID
            
        Returns:
            Dict with 'tools' list and 'total' count
        """
        return self._client._request("GET", f"/mcp/{server_id}/tools")
    
    def call_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Call a tool on an MCP server.
        
        Args:
            server_id: The server ID
            tool_name: Name of the tool to call
            arguments: Tool arguments
            
        Returns:
            Tool call result
        """
        data = {
            "tool_name": tool_name,
            "arguments": arguments or {}
        }
        return self._client._request("POST", f"/mcp/{server_id}/tools/call", json=data)
    
    def get_resources(self, server_id: str) -> Dict[str, Any]:
        """
        Get resources from an MCP server.
        
        Args:
            server_id: The server ID
            
        Returns:
            Dict with 'resources' list and 'total' count
        """
        return self._client._request("GET", f"/mcp/{server_id}/resources")
    
    def read_resource(self, server_id: str, uri: str) -> Dict[str, Any]:
        """
        Read a resource from an MCP server.
        
        Args:
            server_id: The server ID
            uri: Resource URI
            
        Returns:
            Resource content
        """
        data = {"uri": uri}
        return self._client._request("POST", f"/mcp/{server_id}/resources/read", json=data)
    
    def get_prompts(self, server_id: str) -> Dict[str, Any]:
        """
        Get prompts from an MCP server.
        
        Args:
            server_id: The server ID
            
        Returns:
            Dict with 'prompts' list and 'total' count
        """
        return self._client._request("GET", f"/mcp/{server_id}/prompts")
    
    def get_all_tools(self) -> Dict[str, Any]:
        """
        Get all tools from all connected MCP servers.
        
        Returns:
            Dict with 'tools' list and 'total' count
        """
        return self._client._request("GET", "/mcp/tools/all")
    
    # Preset methods
    
    def list_presets(
        self,
        category: Optional[str] = None,
        search: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        List available MCP server presets.
        
        Args:
            category: Filter by category
            search: Search query
            
        Returns:
            Dict with 'items' list and 'total' count
        """
        params = {}
        if category:
            params["category"] = category
        if search:
            params["search"] = search
        
        return self._client._request("GET", "/mcp/presets", params=params)
    
    def get_preset_categories(self) -> Dict[str, Any]:
        """
        Get available preset categories.
        
        Returns:
            Dict with 'categories' list and 'total' count
        """
        return self._client._request("GET", "/mcp/presets/categories")
    
    def get_preset(self, preset_id: str) -> Dict[str, Any]:
        """
        Get details for a specific preset.
        
        Args:
            preset_id: The preset ID
            
        Returns:
            Preset details
        """
        return self._client._request("GET", f"/mcp/presets/{preset_id}")
    
    def install_preset(
        self,
        preset_id: str,
        config: Optional[Dict[str, str]] = None,
        auto_connect: bool = True
    ) -> Dict[str, Any]:
        """
        Install an MCP server from a preset.
        
        Args:
            preset_id: The preset ID to install
            config: Configuration values for presets that require it
            auto_connect: Auto-connect after installation
            
        Returns:
            Installation result with server details
        """
        data = {
            "preset_id": preset_id,
            "auto_connect": auto_connect
        }
        if config:
            data["config"] = config
        
        return self._client._request("POST", "/mcp/presets/install", json=data)
    
    def uninstall_preset(self, preset_id: str) -> Dict[str, Any]:
        """
        Uninstall an MCP server preset.
        
        Args:
            preset_id: The preset ID to uninstall
            
        Returns:
            Uninstallation result
        """
        return self._client._request("POST", f"/mcp/presets/{preset_id}/uninstall")
    
    def get_installed_presets(self) -> Dict[str, Any]:
        """
        Get list of installed presets.
        
        Returns:
            Dict with 'installed' list and 'total' count
        """
        return self._client._request("GET", "/mcp/presets/installed")

