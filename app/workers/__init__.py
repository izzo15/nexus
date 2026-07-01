"""Workers package for Nexus."""

from app.workers.coding_worker import process_task as coding_process_task
from app.workers.research_worker import process_task as research_process_task
from app.workers.automation_worker import process_task as automation_process_task
from app.workers.memory_worker import process_task as memory_process_task
from app.workers.voice_worker import process_task as voice_process_task
from app.workers.chat_worker import process_task as chat_process_task
from app.workers.data_analysis_worker import process_task as data_analysis_process_task

__all__ = [
    "coding_process_task",
    "research_process_task",
    "automation_process_task",
    "memory_process_task",
    "voice_process_task",
    "chat_process_task",
    "data_analysis_process_task"
]