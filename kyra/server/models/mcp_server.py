"""MCP Server model - external MCP servers that agents can connect to."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from sqlalchemy import String, DateTime, JSON, Boolean, Integer, Text, func, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

from kyra.server.database import Base


class MCPServerType(str, Enum):
    """MCP Server connection types."""
    STDIO = "stdio"  # Local process via stdio
    SSE = "sse"  # Server-Sent Events (HTTP)
    HTTP = "http"  # Streamable HTTP
    WEBSOCKET = "websocket"  # WebSocket connection


class MCPServerStatus(str, Enum):
    """MCP Server connection status."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class MCPServer(Base):
    """MCP Server configuration for external tool integration."""
    
    __tablename__ = "mcp_servers"
    
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    
    # Server identification
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    
    # Connection configuration
    server_type: Mapped[MCPServerType] = mapped_column(
        SQLEnum(MCPServerType),
        default=MCPServerType.SSE,
        nullable=False
    )
    
    # For stdio: command and args to spawn the process
    command: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    args: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    env: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON, nullable=True)
    
    # For SSE/HTTP/WebSocket: URL endpoint
    url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    
    # Authentication
    auth_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # "oauth", "api_key", "bearer", None
    auth_config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)  # Auth credentials (encrypted in production)
    
    # Status
    status: Mapped[MCPServerStatus] = mapped_column(
        SQLEnum(MCPServerStatus),
        default=MCPServerStatus.DISCONNECTED,
        nullable=False
    )
    last_connected_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Cached capabilities
    available_tools: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    available_resources: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    available_prompts: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    
    # Settings
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_connect: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    def __repr__(self) -> str:
        return f"<MCPServer(id={self.id}, name={self.name}, type={self.server_type}, status={self.status})>"
    
    def get_tool_names(self) -> List[str]:
        """Get list of tool names from this server."""
        if not self.available_tools:
            return []
        return [tool.get("name", "") for tool in self.available_tools if tool.get("name")]
    
    def get_connection_config(self) -> Dict[str, Any]:
        """Get the connection configuration for FastMCP client."""
        if self.server_type == MCPServerType.STDIO:
            return {
                "command": self.command,
                "args": self.args or [],
                "env": self.env or {}
            }
        else:
            return {
                "url": self.url,
                "auth": self.auth_type,
                "auth_config": self.auth_config or {}
            }

