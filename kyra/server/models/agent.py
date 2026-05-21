"""Agent model - AI agent with role, model preference, and tools."""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import String, DateTime, ForeignKey, JSON, func, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from kyra.server.database import Base

if TYPE_CHECKING:
    from kyra.server.models.network import Network
    from kyra.server.models.task import Task


class AgentRole(str, Enum):
    """Standard agent roles."""
    ASSISTANT = "assistant"
    RESEARCHER = "researcher"
    CODER = "coder"
    ANALYST = "analyst"
    WRITER = "writer"
    FRONTEND = "frontend"
    CUSTOM = "custom"


class AgentStatus(str, Enum):
    """Agent status."""
    IDLE = "idle"
    BUSY = "busy"
    OFFLINE = "offline"


class Agent(Base):
    """AI Agent that can execute tasks."""
    
    __tablename__ = "agents"
    
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    
    # Network relationship
    network_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("networks.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Agent configuration
    role: Mapped[AgentRole] = mapped_column(
        SQLEnum(AgentRole),
        default=AgentRole.ASSISTANT,
        nullable=False
    )
    status: Mapped[AgentStatus] = mapped_column(
        SQLEnum(AgentStatus),
        default=AgentStatus.IDLE,
        nullable=False
    )
    
    # LLM configuration
    model: Mapped[str] = mapped_column(
        String(100),
        default="openrouter/x-ai/grok-4.3",
        nullable=False
    )
    
    # Tools and specializations
    enabled_tools: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        default=list,
        nullable=True
    )
    specializations: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        default=list,
        nullable=True
    )
    
    # Custom instructions
    system_prompt: Mapped[Optional[str]] = mapped_column(
        String(10000),
        nullable=True
    )
    
    # ERC-8004 on-chain deployment
    erc8004_chain: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    erc8004_onchain_id: Mapped[Optional[int]] = mapped_column(
        nullable=True
    )
    erc8004_tx_hash: Mapped[Optional[str]] = mapped_column(
        String(66),
        nullable=True
    )
    erc8004_token_uri: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True
    )
    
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
    
    # Relationships
    network: Mapped["Network"] = relationship("Network", back_populates="agents")
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="agent")
    
    def __repr__(self) -> str:
        return f"<Agent(id={self.id}, name={self.name}, role={self.role})>"




