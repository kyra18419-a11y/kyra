"""Subtask model for breaking down tasks."""

import enum
from datetime import datetime
from typing import Optional, List

from sqlalchemy import Column, String, Text, Enum, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.orm import relationship

from kyra.server.database import Base
from kyra.server.models.base import BaseModel


class SubtaskStatus(str, enum.Enum):
    """Subtask status."""
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class Subtask(BaseModel, Base):
    """Subtask model - child task of a parent task."""
    
    __tablename__ = "subtasks"
    
    # Basic info
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Relationships
    parent_task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    assigned_agent_id = Column(String(36), ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    
    # For subtask dependencies
    depends_on = Column(JSON, default=list)  # List of subtask IDs this depends on
    
    # Status and ordering
    status = Column(Enum(SubtaskStatus), default=SubtaskStatus.PENDING, nullable=False)
    order = Column(Integer, default=0)  # For ordering subtasks
    
    # Execution details
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Review workflow
    reviewed_by_agent_id = Column(String(36), ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    review_notes = Column(Text, nullable=True)
    review_status = Column(String(50), nullable=True)  # approved, rejected, needs_changes
    
    # Relationships
    parent_task = relationship("Task", back_populates="subtasks")
    assigned_agent = relationship("Agent", foreign_keys=[assigned_agent_id])
    reviewed_by = relationship("Agent", foreign_keys=[reviewed_by_agent_id])
    
    @property
    def duration_seconds(self) -> Optional[float]:
        """Calculate task duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "parent_task_id": self.parent_task_id,
            "assigned_agent_id": self.assigned_agent_id,
            "depends_on": self.depends_on or [],
            "status": self.status.value if self.status else None,
            "order": self.order,
            "result": self.result,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "reviewed_by_agent_id": self.reviewed_by_agent_id,
            "review_notes": self.review_notes,
            "review_status": self.review_status,
            "duration_seconds": self.duration_seconds,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }



