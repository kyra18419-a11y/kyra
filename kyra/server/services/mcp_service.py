"""MCP Service - manages MCP server connections and tool execution."""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from contextlib import asynccontextmanager

from fastmcp import Client

from kyra.server.models.mcp_server import MCPServer, MCPServerStatus, MCPServerType
from kyra.server.database import AsyncSessionLocal
from sqlalchemy import select

logger = logging.getLogger(__name__)


class MCPClientManager:
    """Manages FastMCP client connections to MCP servers."""
    
    def __init__(self):
        self._clients: Dict[str, Client] = {}
        self._connected: Dict[str, bool] = {}
        self._lock = asyncio.Lock()
    
    async def connect(self, server: MCPServer) -> Tuple[bool, Optional[str]]:
        """
        Connect to an MCP server.
        
        Args:
            server: MCPServer configuration
            
        Returns:
            Tuple of (success, error_message)
        """
        async with self._lock:
            try:
                # Disconnect existing if any
                if server.id in self._clients:
                    await self._disconnect_internal(server.id)
                
                # Create connection based on server type
                if server.server_type == MCPServerType.STDIO:
                    # For stdio, we pass command and args in MCPConfig format
                    if not server.command:
                        return False, "STDIO server requires a command"
                    
                    # Build MCPConfig-style dict for STDIO transport
                    # FastMCP expects: {"mcpServers": {"server_name": {"command": "...", "args": [...]}}}
                    server_config = {
                        "command": server.command,
                        "args": server.args or []
                    }
                    if server.env:
                        server_config["env"] = server.env
                    
                    mcp_config = {
                        "mcpServers": {
                            server.name: server_config
                        }
                    }
                    
                    client = Client(mcp_config)
                    
                elif server.server_type in (MCPServerType.SSE, MCPServerType.HTTP):
                    if not server.url:
                        return False, f"{server.server_type.value} server requires a URL"
                    
                    # Build client configuration
                    config = {"url": server.url}
                    
                    # Add auth if configured
                    if server.auth_type == "oauth":
                        config["auth"] = "oauth"
                    elif server.auth_type == "bearer" and server.auth_config:
                        # For bearer token, we might need to handle it differently
                        pass
                    
                    client = Client(server.url)
                    
                else:
                    return False, f"Unsupported server type: {server.server_type}"
                
                # Store client
                self._clients[server.id] = client
                self._connected[server.id] = False
                
                # Try to connect and discover capabilities
                async with client:
                    self._connected[server.id] = True
                    
                    # Discover tools
                    tools = []
                    try:
                        tool_list = await client.list_tools()
                        tools = [
                            {
                                "name": tool.name,
                                "description": tool.description,
                                "input_schema": tool.inputSchema if hasattr(tool, 'inputSchema') else None
                            }
                            for tool in tool_list
                        ]
                    except Exception as e:
                        logger.warning(f"Failed to list tools for {server.name}: {e}")
                    
                    # Discover resources
                    resources = []
                    try:
                        resource_list = await client.list_resources()
                        resources = [
                            {
                                "uri": str(r.uri),
                                "name": r.name,
                                "description": r.description if hasattr(r, 'description') else None,
                                "mime_type": r.mimeType if hasattr(r, 'mimeType') else None
                            }
                            for r in resource_list
                        ]
                    except Exception as e:
                        # Many MCP servers don't support resources - only log if it's not "Method not found"
                        if "Method not found" not in str(e):
                            logger.warning(f"Failed to list resources for {server.name}: {e}")
                        else:
                            logger.debug(f"Server {server.name} does not support resources (optional)")
                    
                    # Discover prompts
                    prompts = []
                    try:
                        prompt_list = await client.list_prompts()
                        for p in prompt_list:
                            prompt_dict = {
                                "name": p.name,
                                "description": p.description if hasattr(p, 'description') else None,
                            }
                            
                            # Convert PromptArgument objects to dicts
                            if hasattr(p, 'arguments') and p.arguments:
                                prompt_dict["arguments"] = [
                                    {
                                        "name": arg.name,
                                        "description": arg.description if hasattr(arg, 'description') else None,
                                        "required": arg.required if hasattr(arg, 'required') else False
                                    }
                                    for arg in p.arguments
                                ]
                            else:
                                prompt_dict["arguments"] = []
                            
                            prompts.append(prompt_dict)
                    except Exception as e:
                        # Many MCP servers don't support prompts - only log if it's not "Method not found"
                        if "Method not found" not in str(e):
                            logger.warning(f"Failed to list prompts for {server.name}: {e}")
                        else:
                            logger.debug(f"Server {server.name} does not support prompts (optional)")
                    
                    # Update server with discovered capabilities
                    await self._update_server_capabilities(
                        server.id, tools, resources, prompts, MCPServerStatus.CONNECTED
                    )
                    
                    return True, None
                    
            except Exception as e:
                error_msg = str(e)
                logger.error(f"Failed to connect to MCP server {server.name}: {error_msg}")
                
                # Update server status to error
                await self._update_server_status(server.id, MCPServerStatus.ERROR, error_msg)
                
                # Clean up
                if server.id in self._clients:
                    del self._clients[server.id]
                if server.id in self._connected:
                    del self._connected[server.id]
                
                return False, error_msg
    
    async def disconnect(self, server_id: str) -> bool:
        """Disconnect from an MCP server."""
        async with self._lock:
            return await self._disconnect_internal(server_id)
    
    async def _disconnect_internal(self, server_id: str) -> bool:
        """Internal disconnect without lock."""
        try:
            if server_id in self._clients:
                # The client context manager handles cleanup
                del self._clients[server_id]
            
            if server_id in self._connected:
                del self._connected[server_id]
            
            await self._update_server_status(server_id, MCPServerStatus.DISCONNECTED)
            return True
            
        except Exception as e:
            logger.error(f"Error disconnecting from server {server_id}: {e}")
            return False
    
    def is_connected(self, server_id: str) -> bool:
        """Check if a server is connected."""
        return self._connected.get(server_id, False)
    
    @asynccontextmanager
    async def get_client(self, server: MCPServer):
        """
        Get a connected client for the server.
        
        This creates a new connection each time, as FastMCP clients
        are designed to be used within async context managers.
        """
        try:
            if server.server_type == MCPServerType.STDIO:
                # Build MCPConfig-style dict for STDIO transport
                server_config = {
                    "command": server.command,
                    "args": server.args or []
                }
                if server.env:
                    server_config["env"] = server.env
                
                mcp_config = {
                    "mcpServers": {
                        server.name: server_config
                    }
                }
                
                client = Client(mcp_config)
            else:
                client = Client(server.url)
            
            async with client:
                yield client
                
        except Exception as e:
            logger.error(f"Error getting client for {server.name}: {e}")
            raise
    
    async def call_tool(
        self, 
        server: MCPServer, 
        tool_name: str, 
        arguments: Dict[str, Any]
    ) -> Tuple[bool, Any, Optional[str]]:
        """
        Call a tool on an MCP server.
        
        Args:
            server: MCPServer to call
            tool_name: Name of the tool
            arguments: Tool arguments
            
        Returns:
            Tuple of (success, result, error_message)
        """
        try:
            async with self.get_client(server) as client:
                result = await client.call_tool(tool_name, arguments)
                
                # Extract content from result
                if hasattr(result, 'content') and result.content:
                    # Get text content if available
                    content_parts = []
                    for item in result.content:
                        if hasattr(item, 'text'):
                            content_parts.append(item.text)
                        elif hasattr(item, 'data'):
                            content_parts.append(str(item.data))
                    return True, "\n".join(content_parts) if content_parts else str(result), None
                
                return True, str(result), None
                
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error calling tool {tool_name} on {server.name}: {error_msg}")
            return False, None, error_msg
    
    async def read_resource(
        self, 
        server: MCPServer, 
        uri: str
    ) -> Tuple[bool, Any, Optional[str], Optional[str]]:
        """
        Read a resource from an MCP server.
        
        Returns:
            Tuple of (success, content, mime_type, error_message)
        """
        try:
            async with self.get_client(server) as client:
                result = await client.read_resource(uri)
                
                # Extract content
                content = None
                mime_type = None
                
                if hasattr(result, 'contents') and result.contents:
                    for item in result.contents:
                        if hasattr(item, 'text'):
                            content = item.text
                        if hasattr(item, 'mimeType'):
                            mime_type = item.mimeType
                
                return True, content or str(result), mime_type, None
                
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error reading resource {uri} from {server.name}: {error_msg}")
            return False, None, None, error_msg
    
    async def get_prompt(
        self,
        server: MCPServer,
        prompt_name: str,
        arguments: Optional[Dict[str, str]] = None
    ) -> Tuple[bool, Any, Optional[str]]:
        """
        Get a prompt from an MCP server.
        
        Returns:
            Tuple of (success, prompt_messages, error_message)
        """
        try:
            async with self.get_client(server) as client:
                result = await client.get_prompt(prompt_name, arguments or {})
                
                # Extract messages
                messages = []
                if hasattr(result, 'messages'):
                    for msg in result.messages:
                        messages.append({
                            "role": msg.role if hasattr(msg, 'role') else "user",
                            "content": msg.content if hasattr(msg, 'content') else str(msg)
                        })
                
                return True, messages or str(result), None
                
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error getting prompt {prompt_name} from {server.name}: {error_msg}")
            return False, None, error_msg
    
    async def refresh_capabilities(self, server: MCPServer) -> Tuple[bool, Optional[str]]:
        """Refresh the capabilities (tools, resources, prompts) for a server."""
        try:
            async with self.get_client(server) as client:
                # Discover tools
                tools = []
                try:
                    tool_list = await client.list_tools()
                    tools = [
                        {
                            "name": tool.name,
                            "description": tool.description,
                            "input_schema": tool.inputSchema if hasattr(tool, 'inputSchema') else None
                        }
                        for tool in tool_list
                    ]
                except Exception as e:
                    logger.warning(f"Failed to list tools for {server.name}: {e}")
                
                # Discover resources
                resources = []
                try:
                    resource_list = await client.list_resources()
                    resources = [
                        {
                            "uri": str(r.uri),
                            "name": r.name,
                            "description": r.description if hasattr(r, 'description') else None,
                            "mime_type": r.mimeType if hasattr(r, 'mimeType') else None
                        }
                        for r in resource_list
                    ]
                except Exception as e:
                    # Many MCP servers don't support resources - only log if it's not "Method not found"
                    if "Method not found" not in str(e):
                        logger.warning(f"Failed to list resources for {server.name}: {e}")
                    else:
                        logger.debug(f"Server {server.name} does not support resources (optional)")
                
                # Discover prompts
                prompts = []
                try:
                    prompt_list = await client.list_prompts()
                    prompts = []
                    for p in prompt_list:
                        prompt_dict = {
                            "name": p.name,
                            "description": p.description if hasattr(p, 'description') else None,
                        }
                        
                        # Convert PromptArgument objects to dicts
                        if hasattr(p, 'arguments') and p.arguments:
                            prompt_dict["arguments"] = [
                                {
                                    "name": arg.name,
                                    "description": arg.description if hasattr(arg, 'description') else None,
                                    "required": arg.required if hasattr(arg, 'required') else False
                                }
                                for arg in p.arguments
                            ]
                        else:
                            prompt_dict["arguments"] = []
                        
                        prompts.append(prompt_dict)
                except Exception as e:
                    # Many MCP servers don't support prompts - only log if it's not "Method not found"
                    if "Method not found" not in str(e):
                        logger.warning(f"Failed to list prompts for {server.name}: {e}")
                    else:
                        logger.debug(f"Server {server.name} does not support prompts (optional)")
                
                # Ensure all data is JSON serializable before saving
                import json
                try:
                    json.dumps(tools)
                    json.dumps(resources)
                    json.dumps(prompts)
                except TypeError as e:
                    logger.error(f"JSON serialization failed: {e}")
                    logger.error(f"Tools type: {type(tools)}, Resources type: {type(resources)}, Prompts type: {type(prompts)}")
                    if prompts:
                        logger.error(f"First prompt: {prompts[0]}")
                        logger.error(f"First prompt type: {type(prompts[0])}")
                        if 'arguments' in prompts[0]:
                            logger.error(f"First prompt arguments: {prompts[0]['arguments']}")
                            logger.error(f"Arguments type: {type(prompts[0]['arguments'])}")
                    raise
                
                # Update server with discovered capabilities
                await self._update_server_capabilities(
                    server.id, tools, resources, prompts, MCPServerStatus.CONNECTED
                )
                
                return True, None
                
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to refresh capabilities for {server.name}: {error_msg}")
            return False, error_msg
    
    async def _update_server_status(
        self, 
        server_id: str, 
        status: MCPServerStatus, 
        error: Optional[str] = None
    ):
        """Update server status in database."""
        try:
            async with AsyncSessionLocal() as session:
                query = select(MCPServer).where(MCPServer.id == server_id)
                result = await session.execute(query)
                server = result.scalar_one_or_none()
                
                if server:
                    server.status = status
                    server.last_error = error
                    if status == MCPServerStatus.CONNECTED:
                        server.last_connected_at = datetime.utcnow()
                    
                    await session.commit()
        except Exception as e:
            logger.error(f"Failed to update server status: {e}")
    
    async def _update_server_capabilities(
        self,
        server_id: str,
        tools: List[Dict[str, Any]],
        resources: List[Dict[str, Any]],
        prompts: List[Dict[str, Any]],
        status: MCPServerStatus
    ):
        """Update server capabilities in database."""
        try:
            async with AsyncSessionLocal() as session:
                query = select(MCPServer).where(MCPServer.id == server_id)
                result = await session.execute(query)
                server = result.scalar_one_or_none()
                
                if server:
                    server.available_tools = tools
                    server.available_resources = resources
                    server.available_prompts = prompts
                    server.status = status
                    server.last_connected_at = datetime.utcnow()
                    server.last_error = None
                    
                    await session.commit()
        except Exception as e:
            logger.error(f"Failed to update server capabilities: {e}")


class MCPService:
    """High-level service for MCP operations."""
    
    def __init__(self):
        self.client_manager = MCPClientManager()
    
    async def initialize(self):
        """Initialize the service and auto-connect to enabled servers."""
        try:
            async with AsyncSessionLocal() as session:
                query = select(MCPServer).where(
                    MCPServer.is_enabled == True,
                    MCPServer.auto_connect == True
                )
                result = await session.execute(query)
                servers = result.scalars().all()
                
                for server in servers:
                    logger.info(f"Auto-connecting to MCP server: {server.name}")
                    success, error = await self.client_manager.connect(server)
                    if not success:
                        logger.warning(f"Failed to auto-connect to {server.name}: {error}")
                        
        except Exception as e:
            logger.error(f"Error initializing MCP service: {e}")
    
    async def shutdown(self):
        """Shutdown the service and disconnect all servers."""
        try:
            async with AsyncSessionLocal() as session:
                query = select(MCPServer)
                result = await session.execute(query)
                servers = result.scalars().all()
                
                for server in servers:
                    await self.client_manager.disconnect(server.id)
                    
        except Exception as e:
            logger.error(f"Error shutting down MCP service: {e}")
    
    async def connect_server(self, server_id: str) -> Tuple[bool, Optional[str]]:
        """Connect to an MCP server by ID."""
        async with AsyncSessionLocal() as session:
            query = select(MCPServer).where(MCPServer.id == server_id)
            result = await session.execute(query)
            server = result.scalar_one_or_none()
            
            if not server:
                return False, "Server not found"
            
            return await self.client_manager.connect(server)
    
    async def disconnect_server(self, server_id: str) -> bool:
        """Disconnect from an MCP server by ID."""
        return await self.client_manager.disconnect(server_id)
    
    async def get_all_mcp_tools(self) -> List[Dict[str, Any]]:
        """
        Get all tools from all connected MCP servers.
        
        Returns tools formatted for agent consumption.
        """
        all_tools = []
        
        async with AsyncSessionLocal() as session:
            query = select(MCPServer).where(
                MCPServer.is_enabled == True,
                MCPServer.status == MCPServerStatus.CONNECTED
            )
            result = await session.execute(query)
            servers = result.scalars().all()
            
            for server in servers:
                if server.available_tools:
                    for tool in server.available_tools:
                        # Create a prefixed tool name for uniqueness
                        prefixed_name = f"mcp_{server.name}_{tool['name']}"
                        all_tools.append({
                            "name": prefixed_name,
                            "original_name": tool["name"],
                            "display_name": f"[{server.name}] {tool['name']}",
                            "description": tool.get("description", f"MCP tool from {server.name}"),
                            "server_id": server.id,
                            "server_name": server.name,
                            "parameters_schema": tool.get("input_schema", {
                                "type": "object",
                                "properties": {}
                            }),
                            "category": "mcp",
                            "is_mcp": True
                        })
        
        return all_tools
    
    async def call_mcp_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Tuple[bool, Any, Optional[str]]:
        """Call an MCP tool by server ID and tool name."""
        async with AsyncSessionLocal() as session:
            query = select(MCPServer).where(MCPServer.id == server_id)
            result = await session.execute(query)
            server = result.scalar_one_or_none()
            
            if not server:
                return False, None, "Server not found"
            
            if not server.is_enabled:
                return False, None, "Server is disabled"
            
            return await self.client_manager.call_tool(server, tool_name, arguments)
    
    async def read_mcp_resource(
        self,
        server_id: str,
        uri: str
    ) -> Tuple[bool, Any, Optional[str], Optional[str]]:
        """Read an MCP resource by server ID and URI."""
        async with AsyncSessionLocal() as session:
            query = select(MCPServer).where(MCPServer.id == server_id)
            result = await session.execute(query)
            server = result.scalar_one_or_none()
            
            if not server:
                return False, None, None, "Server not found"
            
            if not server.is_enabled:
                return False, None, None, "Server is disabled"
            
            return await self.client_manager.read_resource(server, uri)
    
    async def get_mcp_prompt(
        self,
        server_id: str,
        prompt_name: str,
        arguments: Optional[Dict[str, str]] = None
    ) -> Tuple[bool, Any, Optional[str]]:
        """Get an MCP prompt by server ID and prompt name."""
        async with AsyncSessionLocal() as session:
            query = select(MCPServer).where(MCPServer.id == server_id)
            result = await session.execute(query)
            server = result.scalar_one_or_none()
            
            if not server:
                return False, None, "Server not found"
            
            if not server.is_enabled:
                return False, None, "Server is disabled"
            
            return await self.client_manager.get_prompt(server, prompt_name, arguments)
    
    async def refresh_server_capabilities(self, server_id: str) -> Tuple[bool, Optional[str]]:
        """Refresh capabilities for a server."""
        async with AsyncSessionLocal() as session:
            query = select(MCPServer).where(MCPServer.id == server_id)
            result = await session.execute(query)
            server = result.scalar_one_or_none()
            
            if not server:
                return False, "Server not found"
            
            return await self.client_manager.refresh_capabilities(server)


# Global instance
_mcp_service: Optional[MCPService] = None


def get_mcp_service() -> MCPService:
    """Get the global MCP service instance."""
    global _mcp_service
    if _mcp_service is None:
        _mcp_service = MCPService()
    return _mcp_service


async def init_mcp_service():
    """Initialize the MCP service."""
    service = get_mcp_service()
    await service.initialize()


async def shutdown_mcp_service():
    """Shutdown the MCP service."""
    service = get_mcp_service()
    await service.shutdown()

