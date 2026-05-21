"""Task schemas."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Literal

from pydantic import BaseModel, Field

from kyra.server.models.task import TaskStatus


class RunMode(str, Enum):
    """Task run modes."""
    DIRECT = "direct"           # Run immediately with single agent
    DECOMPOSE = "decompose"     # Break into subtasks and assign to agents
    MANUAL = "manual"           # Don't run, wait for manual trigger


class TaskBase(BaseModel):
    """Base task schema."""
    description: str = Field(..., min_length=1, max_length=50000, description="Task description")
    name: Optional[str] = Field(None, max_length=255, description="Task name (auto-generated if not provided)")


class TaskCreate(TaskBase):
    """Schema for creating a task."""
    network_id: str = Field(..., description="Network ID to run task in")
    agent_id: Optional[str] = Field(None, description="Specific agent ID (auto-assigned if not provided)")
    run_mode: RunMode = Field(
        default=RunMode.DIRECT, 
        description="How to execute the task: 'direct' (single agent), 'decompose' (subtasks), or 'manual' (don't auto-run)"
    )


class TaskUpdate(BaseModel):
    """Schema for updating a task."""
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=50000)


class TaskContinue(BaseModel):
    """Schema for continuing a task."""
    message: str = Field(..., min_length=1, max_length=50000, description="Continuation message")


class TaskRead(TaskBase):
    """Schema for reading a task."""
    id: str
    network_id: str
    agent_id: Optional[str]
    status: TaskStatus
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    duration_seconds: Optional[float] = None
    
    class Config:
        from_attributes = True


class TaskList(BaseModel):
    """Schema for list of tasks."""
    items: List[TaskRead]
    total: int



