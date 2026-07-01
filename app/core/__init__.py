"""Core module for Nexus AI Assistant."""

# Only import what won't cause circular dependencies
from app.core.config import settings

# Lazy imports - use these in your code instead of importing directly
def get_task_router():
    from app.core.router import TaskRouter
    return TaskRouter()

def get_llm_client():
    from app.core.llm import LLMClient
    return LLMClient()

__all__ = ["settings", "get_task_router", "get_llm_client"]
