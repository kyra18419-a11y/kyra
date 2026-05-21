"""Network schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class NetworkBase(BaseModel):
    """Base network schema."""
    name: str = Field(..., min_length=1, max_length=255, description="Network name")
    description: Optional[str] = Field(None, max_length=1000, description="Network description")


class NetworkCreate(NetworkBase):
    """Schema for creating an network."""
    pass


class NetworkUpdate(BaseModel):
    """Schema for updating an network."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)


class NetworkRead(NetworkBase):
    """Schema for reading an network."""
    id: str
    created_at: datetime
    updated_at: datetime
    agent_count: int = Field(0, description="Number of agents in network")
    task_count: int = Field(0, description="Number of tasks in network")
    
    class Config:
        from_attributes = True


class NetworkList(BaseModel):
    """Schema for list of networks."""
    items: List[NetworkRead]
    total: int




