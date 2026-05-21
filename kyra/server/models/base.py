"""Base model with common fields."""

import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, func


class BaseModel:
    """Base model mixin with common fields."""
    
    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    
    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )
    
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )



