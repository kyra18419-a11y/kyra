"""Agent message model for inter-agent communication."""

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import Column, String, Text, Enum, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship

from kyra.server.database import Base
from kyra.server.models.base import BaseModel


class MessageType(str, enum.Enum):
    """Type of agent message."""
    TASK_RESULT = "task_result"       # Sharing task results
    REVIEW_REQUEST = "review_request"  # Asking another agent to review
    REVIEW_RESPONSE = "review_response" # Review feedback
    QUESTION = "question"              # Asking for clarification
    ANSWER = "answer"                  # Answering a question
    ISSUE = "issue"                    # Reporting an issue
    CONFLICT = "conflict"              # Reporting a conflict
    SUGGESTION = "suggestion"          # Making a suggestion
    HANDOFF = "handoff"               # Handing off work to another agent
    NOTIFICATION = "notification"      # General notification


class AgentMessage(BaseModel, Base):
    """Message between agents for collaboration."""
    
    __tablename__ = "agent_messages"
    
    # Sender and recipient
    from_agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    to_agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=True)  # null = broadcast
    
    # Context
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True)
    subtask_id = Column(String(36), ForeignKey("subtasks.id", ondelete="CASCADE"), nullable=True)
    network_id = Column(String(36), ForeignKey("networks.id", ondelete="CASCADE"), nullable=False)
    
    # Message content
    message_type = Column(Enum(MessageType), default=MessageType.NOTIFICATION, nullable=False)
    subject = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    extra_data = Column(JSON, default=dict)  # Additional structured data
    
    # Threading
    reply_to_id = Column(String(36), ForeignKey("agent_messages.id", ondelete="SET NULL"), nullable=True)
    thread_id = Column(String(36), nullable=True)  # Groups related messages
    
    # Status
    is_read = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    priority = Column(String(20), default="normal")  # low, normal, high, urgent
    
    # Relationships
    from_agent = relationship("Agent", foreign_keys=[from_agent_id])
    to_agent = relationship("Agent", foreign_keys=[to_agent_id])
    task = relationship("Task")
    subtask = relationship("Subtask")
    reply_to = relationship("AgentMessage", remote_side="AgentMessage.id")
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "from_agent_id": self.from_agent_id,
            "to_agent_id": self.to_agent_id,
            "task_id": self.task_id,
            "subtask_id": self.subtask_id,
            "network_id": self.network_id,
            "message_type": self.message_type.value if self.message_type else None,
            "subject": self.subject,
            "content": self.content,
            "extra_data": self.extra_data,
            "reply_to_id": self.reply_to_id,
            "thread_id": self.thread_id,
            "is_read": self.is_read,
            "is_resolved": self.is_resolved,
            "priority": self.priority,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

