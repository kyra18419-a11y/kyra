"""Agent schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from kyra.server.models.agent import AgentRole, AgentStatus


class AgentBase(BaseModel):
    """Base agent schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Agent name")
    description: Optional[str] = Field(None, max_length=1000, description="Agent description")
    role: AgentRole = Field(AgentRole.ASSISTANT, description="Agent role")
    model: str = Field("openrouter/x-ai/grok-4.3", description="LLM model to use")
    enabled_tools: Optional[List[str]] = Field(None, description="List of enabled tool names (empty = all tools)")
    specializations: Optional[List[str]] = Field(None, description="Agent specializations")
    system_prompt: Optional[str] = Field(None, max_length=10000, description="Custom system prompt")


class AgentCreate(AgentBase):
    """Schema for creating an agent."""
    network_id: str = Field(..., description="Network ID the agent belongs to")


class AgentUpdate(BaseModel):
    """Schema for updating an agent."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    role: Optional[AgentRole] = None
    model: Optional[str] = None
    enabled_tools: Optional[List[str]] = None
    specializations: Optional[List[str]] = None
    system_prompt: Optional[str] = Field(None, max_length=10000)


class AgentRead(AgentBase):
    """Schema for reading an agent."""
    id: str
    network_id: str
    status: AgentStatus
    erc8004_chain: Optional[str] = None
    erc8004_onchain_id: Optional[int] = None
    erc8004_tx_hash: Optional[str] = None
    erc8004_token_uri: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class AgentList(BaseModel):
    """Schema for list of agents."""
    items: List[AgentRead]
    total: int


