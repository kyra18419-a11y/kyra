"""MCP Server schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from kyra.server.models.mcp_server import MCPServerType, MCPServerStatus


class MCPToolSchema(BaseModel):
    """Schema for an MCP tool."""
    name: str
    description: Optional[str] = None
    input_schema: Optional[Dict[str, Any]] = None


class MCPResourceSchema(BaseModel):
    """Schema for an MCP resource."""
    uri: str
    name: Optional[str] = None
    description: Optional[str] = None
    mime_type: Optional[str] = None


class MCPPromptSchema(BaseModel):
    """Schema for an MCP prompt."""
    name: str
    description: Optional[str] = None
    arguments: Optional[List[Dict[str, Any]]] = None


class MCPServerBase(BaseModel):
    """Base MCP server schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Server name")
    description: Optional[str] = Field(None, max_length=1000, description="Server description")
    server_type: MCPServerType = Field(MCPServerType.SSE, description="Connection type")
    
    # STDIO configuration
    command: Optional[str] = Field(None, max_length=500, description="Command to run (for stdio)")
    args: Optional[List[str]] = Field(None, description="Command arguments (for stdio)")
    env: Optional[Dict[str, str]] = Field(None, description="Environment variables (for stdio)")
    
    # URL configuration
    url: Optional[str] = Field(None, max_length=1000, description="Server URL (for SSE/HTTP/WebSocket)")
    
    # Authentication
    auth_type: Optional[str] = Field(None, description="Auth type: oauth, api_key, bearer, or None")
    auth_config: Optional[Dict[str, Any]] = Field(None, description="Auth configuration")
    
    # Settings
    is_enabled: bool = Field(True, description="Whether the server is enabled")
    auto_connect: bool = Field(True, description="Auto-connect on startup")
    timeout_seconds: int = Field(30, ge=5, le=300, description="Connection timeout")
    
    @field_validator('server_type', mode='before')
    @classmethod
    def validate_server_type(cls, v):
        if isinstance(v, str):
            return MCPServerType(v)
        return v


class MCPServerCreate(MCPServerBase):
    """Schema for creating an MCP server."""
    pass


class MCPServerUpdate(BaseModel):
    """Schema for updating an MCP server."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    server_type: Optional[MCPServerType] = None
    command: Optional[str] = Field(None, max_length=500)
    args: Optional[List[str]] = None
    env: Optional[Dict[str, str]] = None
    url: Optional[str] = Field(None, max_length=1000)
    auth_type: Optional[str] = None
    auth_config: Optional[Dict[str, Any]] = None
    is_enabled: Optional[bool] = None
    auto_connect: Optional[bool] = None
    timeout_seconds: Optional[int] = Field(None, ge=5, le=300)


class MCPServerRead(MCPServerBase):
    """Schema for reading an MCP server."""
    id: str
    status: MCPServerStatus
    last_connected_at: Optional[datetime] = None
    last_error: Optional[str] = None
    available_tools: Optional[List[Dict[str, Any]]] = None
    available_resources: Optional[List[Dict[str, Any]]] = None
    available_prompts: Optional[List[Dict[str, Any]]] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MCPServerList(BaseModel):
    """Schema for list of MCP servers."""
    items: List[MCPServerRead]
    total: int


class MCPServerToolsResponse(BaseModel):
    """Response schema for MCP server tools."""
    server_id: str
    server_name: str
    tools: List[MCPToolSchema]
    total: int


class MCPServerResourcesResponse(BaseModel):
    """Response schema for MCP server resources."""
    server_id: str
    server_name: str
    resources: List[MCPResourceSchema]
    total: int


class MCPServerPromptsResponse(BaseModel):
    """Response schema for MCP server prompts."""
    server_id: str
    server_name: str
    prompts: List[MCPPromptSchema]
    total: int


class MCPToolCallRequest(BaseModel):
    """Request schema for calling an MCP tool."""
    tool_name: str = Field(..., description="Name of the tool to call")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Tool arguments")


class MCPToolCallResponse(BaseModel):
    """Response schema for MCP tool call."""
    success: bool
    server_id: str
    tool_name: str
    result: Optional[Any] = None
    error: Optional[str] = None


class MCPResourceReadRequest(BaseModel):
    """Request schema for reading an MCP resource."""
    uri: str = Field(..., description="Resource URI to read")


class MCPResourceReadResponse(BaseModel):
    """Response schema for MCP resource read."""
    success: bool
    server_id: str
    uri: str
    content: Optional[Any] = None
    mime_type: Optional[str] = None
    error: Optional[str] = None


class MCPConnectionStatus(BaseModel):
    """Status of MCP server connection."""
    server_id: str
    server_name: str
    status: MCPServerStatus
    connected: bool
    tools_count: int = 0
    resources_count: int = 0
    prompts_count: int = 0
    last_error: Optional[str] = None

