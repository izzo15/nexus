"""Queue utility - pushes tasks to Redis lists for the task runner."""

import json
import redis
from datetime import datetime
from app.core.config import settings


def enqueue_task(worker_type: str, task_data: dict):
    """Push a task to the Redis queue for processing."""
    import uuid
    
    r = redis.from_url(settings.redis_url, protocol=2, socket_timeout=5, retry_on_timeout=True)
    queue_key = f"nexus:queue:{worker_type.replace('_worker', '')}"
    
    # Ensure task has an ID
    if "id" not in task_data:
        task_data["id"] = str(uuid.uuid4())
    
    task_id = task_data["id"]
    
    # Store initial task in Redis for status tracking
    task_key = f"nexus:task:{task_id}"
    r.set(task_key, json.dumps({
        **task_data,
        "status": "pending",
        "created_at": datetime.now().isoformat()
    }))
    
    # Push to the right side of the list
    r.rpush(queue_key, json.dumps(task_data, default=str))
    
    # Return a simple job-like object
    class SimpleJob:
        def __init__(self, task_id):
            self.id = task_id
    
    return SimpleJob(task_id)
