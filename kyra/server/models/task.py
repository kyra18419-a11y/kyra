"""Task model - task assigned to an network/agent."""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, Optional

from sqlalchemy import String, DateTime, ForeignKey, JSON, Text, func, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from kyra.server.database import Base

if TYPE_CHECKING:
    from kyra.server.models.network import Network
    from kyra.server.models.agent import Agent


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    DECOMPOSING = "decomposing"  # Breaking into subtasks
    READY = "ready"  # Decomposed and ready to run subtasks
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    IN_REVIEW = "in_review"  # Subtasks completed, awaiting review


class Task(Base):
    """Task to be executed by an agent."""
    
    __tablename__ = "tasks"
    
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    
    # Task content
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Relationships
    network_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("networks.id", ondelete="CASCADE"),
        nullable=False
    )
    agent_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True
    )
    
    # Status and result
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus),
        default=TaskStatus.PENDING,
        nullable=False
    )
    result: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True
    )
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Execution tracking
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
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
    network: Mapped["Network"] = relationship("Network", back_populates="tasks")
    agent: Mapped[Optional["Agent"]] = relationship("Agent", back_populates="tasks")
    subtasks = relationship("Subtask", back_populates="parent_task", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Task(id={self.id}, status={self.status})>"
    
    @property
    def duration_seconds(self) -> Optional[float]:
        """Calculate task duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


