"""Task management API endpoints."""

from fastapi import APIRouter, HTTPException, status
from typing import List, Optional
from datetime import datetime
import json

from app.models.task import TaskCreate, TaskInDB, TaskStatus, WorkerType
from app.utils.queue import enqueue_task
import redis
from app.core.config import settings

router = APIRouter()

def get_redis_client():
    return redis.from_url(settings.redis_url, protocol=2, socket_timeout=5, retry_on_timeout=True)


@router.get("/", status_code=200)
async def list_tasks() -> List[TaskInDB]:
    # In a real implementation, this would fetch tasks from a database
    return []


@router.post("/", status_code=201)
async def create_task(task: TaskCreate) -> TaskInDB:
    # Prepare task data for queuing
    task_data = task.model_dump()
    
    # Get the worker type as string for queue
    worker_type_str = task.worker_type.value if hasattr(task.worker_type, 'value') else str(task.worker_type)
    job = enqueue_task(worker_type_str, task_data)

    # Return a task model with the job ID as the task ID
    return TaskInDB(
        id=job.id,
        title=task.title,
        description=task.description,
        worker_type=task.worker_type,
        status=TaskStatus.pending
    )


@router.get("/{task_id}", status_code=200)
async def get_task(task_id: str):
    """Fetch a task by ID from Redis storage."""
    r = get_redis_client()
    task_key = f"nexus:task:{task_id}"
    task_json = r.get(task_key)
    if not task_json:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Handle bytes response from Redis
    if isinstance(task_json, bytes):
        task_json = task_json.decode("utf-8")
    
    try:
        task_data = json.loads(task_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Task data corrupted")
    
    # Ensure consistent field names for the dashboard
    if task_data.get("updated_at") is None:
        task_data["updated_at"] = None
    
    return task_data


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str):
    # In a real implementation, this would cancel the job and remove from database
    return None
