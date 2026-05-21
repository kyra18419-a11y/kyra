"""X402 Agent schemas for request/response validation."""

from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, HttpUrl


# ============== Wallet Schemas ==============

class WalletBalance(BaseModel):
    """Balance for a specific chain."""
    chain: str = Field(..., description="Chain key (e.g., 'base', 'base_sepolia')")
    chain_name: str = Field(..., description="Human readable chain name")
    balance: str = Field(..., description="Human readable balance with decimals")
    balance_raw: str = Field(..., description="Raw balance in smallest unit")
    token: str = Field(..., description="Token symbol (e.g., 'USDC')")
    chain_id: int = Field(..., description="Chain ID")
    error: Optional[str] = Field(None, description="Error message if fetch failed")


class WalletInfo(BaseModel):
    """Wallet configuration status."""
    configured: bool = Field(..., description="Whether X402 wallet is configured")
    enabled: bool = Field(..., description="Whether X402 feature is enabled")
    address: Optional[str] = Field(None, description="Wallet address (if configured)")
    facilitator_url: str = Field(..., description="X402 facilitator URL")
    balances: List[WalletBalance] = Field(default_factory=list, description="Token balances on supported chains")


# ============== X402 Agent Schemas ==============

class X402AgentBase(BaseModel):
    """Base X402 agent schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Agent display name")
    description: Optional[str] = Field(None, max_length=2000, description="Agent description")
    endpoint_url: str = Field(..., description="X402-protected endpoint URL")
    method: str = Field("POST", description="HTTP method: GET or POST")
    pay_to_address: Optional[str] = Field(None, max_length=42, description="Wallet address for payments")
    price: str = Field("$0.01", description="Price per request")
    icon: Optional[str] = Field(None, max_length=100, description="Lucide icon name")
    category: Optional[str] = Field(None, max_length=100, description="Agent category")
    tags: Optional[str] = Field(None, max_length=500, description="Comma-separated tags")
    input_schema: Optional[str] = Field(None, max_length=4000, description="JSON input schema")


class X402AgentCreate(X402AgentBase):
    """Schema for creating an X402 agent."""
    pass


class X402AgentUpdate(BaseModel):
    """Schema for updating an X402 agent."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    endpoint_url: Optional[str] = None
    method: Optional[str] = Field(None, description="HTTP method: GET or POST")
    pay_to_address: Optional[str] = Field(None, max_length=42)
    price: Optional[str] = None
    is_enabled: Optional[bool] = None
    icon: Optional[str] = Field(None, max_length=100)
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[str] = Field(None, max_length=500)
    input_schema: Optional[str] = Field(None, max_length=4000, description="JSON input schema")


class X402AgentRead(X402AgentBase):
    """Schema for reading an X402 agent."""
    id: str
    is_preset: bool
    preset_id: Optional[str]
    is_enabled: bool
    last_used_at: Optional[datetime]
    total_requests: int
    total_spent_usd: float
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class X402AgentList(BaseModel):
    """Schema for list of X402 agents."""
    items: List[X402AgentRead]
    total: int


# ============== X402 Preset Schemas ==============

class X402PresetConfigField(BaseModel):
    """Configuration field for a preset."""
    name: str
    type: str = "string"
    description: str
    required: bool = False
    default: Optional[str] = None


class ChainSupportSchema(BaseModel):
    """Chain and token support information."""
    chain: str = Field(..., description="Blockchain name (e.g., Base, Solana)")
    network: str = Field(..., description="Network type: mainnet or testnet")
    token: str = Field(..., description="Payment token (e.g., USDC)")
    chain_id: Optional[int] = Field(None, description="EVM chain ID if applicable")


class InputFieldSchema(BaseModel):
    """Input field for an agent's input schema."""
    name: str = Field(..., description="Field name")
    type: str = Field(..., description="Field type: string, number, boolean, array, object")
    description: str = Field(..., description="Field description")
    required: bool = Field(True, description="Whether the field is required")
    default: Optional[Any] = Field(None, description="Default value")
    enum: Optional[List[str]] = Field(None, description="Allowed values for enum types")


class X402Preset(BaseModel):
    """X402 agent preset from the curated catalog."""
    id: str = Field(..., description="Unique preset identifier")
    name: str = Field(..., description="Display name")
    description: str = Field(..., description="What this agent does")
    category: str = Field(..., description="Category (e.g., 'ai-agents', 'crypto')")
    endpoint_url: str = Field(..., description="X402-protected endpoint URL")
    price: str = Field(..., description="Typical price per request")
    method: str = Field("POST", description="HTTP method: GET or POST")
    icon: str = Field("Bot", description="Lucide icon name")
    tags: List[str] = Field(default_factory=list, description="Tags for filtering")
    homepage: Optional[str] = Field(None, description="Project homepage URL")
    docs_url: Optional[str] = Field(None, description="Documentation URL")
    is_installed: bool = Field(False, description="Whether already installed")
    requires_config: bool = Field(False, description="Whether config is needed")
    config_fields: Optional[List[X402PresetConfigField]] = None
    is_demo: bool = Field(False, description="Whether this is a demo/test endpoint")
    # Chain support
    supported_chains: List[ChainSupportSchema] = Field(default_factory=list, description="Supported blockchain networks")
    facilitator: Optional[str] = Field(None, description="Recommended facilitator")
    # Input schema for specific input requirements
    input_schema: List[InputFieldSchema] = Field(default_factory=list, description="Expected input fields for the agent")


class X402PresetList(BaseModel):
    """List of X402 presets."""
    items: List[X402Preset]
    total: int


class X402PresetCategory(BaseModel):
    """Preset category with count."""
    id: str
    name: str
    description: str
    count: int


class X402PresetCategoryList(BaseModel):
    """List of preset categories."""
    categories: List[X402PresetCategory]
    total: int


class X402PresetInstallRequest(BaseModel):
    """Request to install a preset."""
    preset_id: str = Field(..., description="Preset ID to install")
    config: Optional[Dict[str, str]] = Field(None, description="Configuration values")


class X402PresetInstallResponse(BaseModel):
    """Response from installing a preset."""
    success: bool
    agent: Optional[X402AgentRead] = None
    message: str
    requires_config: bool = False
    missing_config: Optional[List[str]] = None


# ============== Chat Schemas ==============

class X402ChatRequest(BaseModel):
    """Request to chat with an X402 agent."""
    message: str = Field("", min_length=0, description="Message to send (may be empty for GET agents)")
    conversation_id: Optional[str] = Field(None, description="Optional conversation ID for context")


class X402ChatResponse(BaseModel):
    """Response from X402 agent chat."""
    success: bool
    agent_id: str
    message: Optional[str] = None
    response: Optional[str] = None
    error: Optional[str] = None
    payment_made: bool = False
    amount_paid: Optional[str] = None
    transaction_hash: Optional[str] = None


# ============== Discovery Schemas ==============

class X402DiscoverRequest(BaseModel):
    """Request to discover X402 info from an endpoint."""
    url: str = Field(..., description="URL to probe for X402 info")


class X402DiscoverResponse(BaseModel):
    """Response from X402 endpoint discovery."""
    success: bool
    url: str
    is_x402: bool = False
    pay_to_address: Optional[str] = None
    price: Optional[str] = None
    accepts: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None

