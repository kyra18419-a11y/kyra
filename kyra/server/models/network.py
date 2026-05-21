"""Network model - workspace container for agents."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from kyra.server.database import Base

if TYPE_CHECKING:
    from kyra.server.models.agent import Agent
    from kyra.server.models.task import Task


class Network(Base):
    """Virtual network - a workspace that contains agents."""
    
    __tablename__ = "networks"
    
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=True)
    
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
    agents: Mapped[List["Agent"]] = relationship(
        "Agent",
        back_populates="network",
        cascade="all, delete-orphan"
    )
    tasks: Mapped[List["Task"]] = relationship(
        "Task",
        back_populates="network",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Network(id={self.id}, name={self.name})>"




