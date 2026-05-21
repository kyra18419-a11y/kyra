"""Tool schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from kyra.server.models.tool import ToolCategory


class ToolRead(BaseModel):
    """Schema for reading a tool."""
    id: str
    name: str
    display_name: str
    description: str
    category: ToolCategory
    is_enabled: bool
    is_builtin: bool
    parameters_schema: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ToolList(BaseModel):
    """Schema for list of tools."""
    items: List[ToolRead]
    total: int




