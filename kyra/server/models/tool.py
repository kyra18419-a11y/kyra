"""Tool model - available tools for agents."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from sqlalchemy import String, DateTime, JSON, Boolean, func, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

from kyra.server.database import Base


class ToolCategory(str, Enum):
    """Tool categories."""
    WEB = "web"
    FILE = "file"
    CODE = "code"
    DATA = "data"
    COMMUNICATION = "communication"
    CUSTOM = "custom"


class Tool(Base):
    """Tool available for agents to use."""
    
    __tablename__ = "tools"
    
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    
    # Tool identification
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    
    # Category and status
    category: Mapped[ToolCategory] = mapped_column(
        SQLEnum(ToolCategory),
        default=ToolCategory.CUSTOM,
        nullable=False
    )
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_builtin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Tool schema (JSON Schema for parameters)
    parameters_schema: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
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
    
    def __repr__(self) -> str:
        return f"<Tool(name={self.name}, category={self.category})>"




