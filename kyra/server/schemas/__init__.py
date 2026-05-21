"""Pydantic schemas for request/response validation."""

from kyra.server.schemas.network import (
    NetworkCreate,
    NetworkUpdate,
    NetworkRead,
    NetworkList,
)
from kyra.server.schemas.agent import (
    AgentCreate,
    AgentUpdate,
    AgentRead,
    AgentList,
)
from kyra.server.schemas.erc8004 import (
    AgentDeployRequest,
    AgentDeployResponse,
)
from kyra.server.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskRead,
    TaskList,
    TaskContinue,
)
from kyra.server.schemas.tool import (
    ToolRead,
    ToolList,
)
from kyra.server.schemas.mcp_server import (
    MCPServerCreate,
    MCPServerUpdate,
    MCPServerRead,
    MCPServerList,
    MCPToolSchema,
    MCPResourceSchema,
    MCPPromptSchema,
    MCPServerToolsResponse,
    MCPServerResourcesResponse,
    MCPServerPromptsResponse,
    MCPToolCallRequest,
    MCPToolCallResponse,
    MCPResourceReadRequest,
    MCPResourceReadResponse,
    MCPConnectionStatus,
)
from kyra.server.schemas.x402 import (
    WalletInfo,
    X402AgentCreate,
    X402AgentUpdate,
    X402AgentRead,
    X402AgentList,
    X402Preset,
    X402PresetList,
    X402PresetCategory,
    X402PresetCategoryList,
    X402PresetConfigField,
    X402PresetInstallRequest,
    X402PresetInstallResponse,
    X402ChatRequest,
    X402ChatResponse,
    X402DiscoverRequest,
    X402DiscoverResponse,
)

__all__ = [
    # Network
    "NetworkCreate",
    "NetworkUpdate",
    "NetworkRead",
    "NetworkList",
    # Agent
    "AgentCreate",
    "AgentUpdate",
    "AgentRead",
    "AgentList",
    "AgentDeployRequest",
    "AgentDeployResponse",
    # Task
    "TaskCreate",
    "TaskUpdate",
    "TaskRead",
    "TaskList",
    "TaskContinue",
    # Tool
    "ToolRead",
    "ToolList",
    # MCP Server
    "MCPServerCreate",
    "MCPServerUpdate",
    "MCPServerRead",
    "MCPServerList",
    "MCPToolSchema",
    "MCPResourceSchema",
    "MCPPromptSchema",
    "MCPServerToolsResponse",
    "MCPServerResourcesResponse",
    "MCPServerPromptsResponse",
    "MCPToolCallRequest",
    "MCPToolCallResponse",
    "MCPResourceReadRequest",
    "MCPResourceReadResponse",
    "MCPConnectionStatus",
    # X402
    "WalletInfo",
    "X402AgentCreate",
    "X402AgentUpdate",
    "X402AgentRead",
    "X402AgentList",
    "X402Preset",
    "X402PresetList",
    "X402PresetCategory",
    "X402PresetCategoryList",
    "X402PresetConfigField",
    "X402PresetInstallRequest",
    "X402PresetInstallResponse",
    "X402ChatRequest",
    "X402ChatResponse",
    "X402DiscoverRequest",
    "X402DiscoverResponse",
]




