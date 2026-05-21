"""X402 Agent model - External AI agents that accept X402 crypto payments."""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, DateTime, Boolean, Float, func
from sqlalchemy.orm import Mapped, mapped_column

from kyra.server.database import Base


class X402Agent(Base):
    """External AI agent that accepts X402 crypto payments."""
    
    __tablename__ = "x402_agents"
    
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    
    # X402 endpoint configuration
    endpoint_url: Mapped[str] = mapped_column(String(500), nullable=False)
    method: Mapped[str] = mapped_column(String(10), default="POST", nullable=False)  # HTTP method: GET or POST
    pay_to_address: Mapped[Optional[str]] = mapped_column(String(42), nullable=True)  # Ethereum address
    price: Mapped[str] = mapped_column(String(50), default="$0.01", nullable=False)  # e.g., "$0.01", "0.001 ETH"
    input_schema: Mapped[Optional[str]] = mapped_column(String(4000), nullable=True)  # JSON string of input schema
    
    # Preset tracking
    is_preset: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    preset_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Status
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Usage statistics
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    total_requests: Mapped[int] = mapped_column(default=0, nullable=False)
    total_spent_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    
    # Metadata
    icon: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # Lucide icon name
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tags: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)  # Comma-separated
    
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
        return f"<X402Agent(id={self.id}, name={self.name}, endpoint={self.endpoint_url})>"

