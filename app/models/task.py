"""Task models for Nexus AI Assistant."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel


class TaskStatus(str, Enum):
    """Task status enumeration."""
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class IntentType(str, Enum):
    """User intent classification types."""
    CHAT = "chat"
    WEB_SEARCH = "web_search"
    CODING_AGENT = "coding_agent"
    AUTOMATION_AGENT = "automation_agent"
    MEMORY_SYSTEM = "memory_system"
    VOICE_RESPONSE = "voice_response"


class WorkerType(str, Enum):
    """Worker types for task routing."""
    CODING_WORKER = "coding_worker"
    AUTOMATION_WORKER = "automation_worker"
    RESEARCH_WORKER = "research_worker"
    MEMORY_WORKER = "memory_worker"
    VOICE_WORKER = "voice_worker"
    CHAT_WORKER = "chat_worker"
    DATA_ANALYSIS_WORKER = "data_analysis_worker"


class TaskBase(BaseModel):
    """Base task model."""
    title: str
    description: Optional[str] = None
    worker_type: WorkerType


class TaskCreate(TaskBase):
    """Task creation model."""
    pass


class TaskInDB(TaskBase):
    """Task database model."""
    id: str
    status: TaskStatus = TaskStatus.pending
    created_at: datetime = datetime.now()
    updated_at: Optional[datetime] = None
    intent: Optional[IntentType] = None
    input_text: Optional[str] = None
    result: Optional[dict] = None