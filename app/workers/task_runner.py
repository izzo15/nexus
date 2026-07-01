"""Windows-compatible task runner - processes tasks from Redis queues."""

from app.env_setup import *   # first line

import json
import asyncio
import time
import redis
from app.core.config import settings
from app.workers.coding_worker import process_task as coding_process
from app.workers.research_worker import process_task as research_process
from app.workers.automation_worker import process_task as automation_process
from app.workers.chat_worker import process_task as chat_process
from app.workers.memory_worker import process_task as memory_process
from app.workers.voice_worker import process_task as voice_process
from app.workers.data_analysis_worker import process_task as data_analysis_process
from app.workers.innovation_worker import process_task as innovation_process
from app.workers.shadow_tracer import trace_task

WORKER_MAP = {
    "coding_worker": coding_process,
    "research_worker": research_process,
    "automation_worker": automation_process,
    "chat_worker": chat_process,
    "memory_worker": memory_process,
    "voice_worker": voice_process,
    "data_analysis_worker": data_analysis_process,
    "innovation_worker": innovation_process,
}

QUEUE_KEYS = ["nexus:queue:coding", "nexus:queue:research",
              "nexus:queue:automation", "nexus:queue:chat",
              "nexus:queue:memory", "nexus:queue:voice",
              "nexus:queue:data_analysis", "nexus:queue:innovation"]


async def process_job(worker_type: str, task_data: dict):
    """Process a single task with shadow tracing."""
    from datetime import datetime

    r = redis.from_url(settings.redis_url, protocol=2, socket_timeout=5, retry_on_timeout=True)
    task_id = task_data.get("id")

    with trace_task(task_data) as tracer:
        func = WORKER_MAP.get(worker_type)
        if not func:
            print(f"Unknown worker type: {worker_type}")
            return None

        tracer.add_event("task_started", {"worker": worker_type})

        # Store initial task status
        task_key = f"nexus:task:{task_id}"
        r.set(task_key, json.dumps({
            **task_data,
            "status": "running",
            "created_at": datetime.now().isoformat()
        }))

        try:
            result = await func(task_data, tracer=tracer)
            tracer.add_event("task_completed", {
                "status": "completed",
                "result": str(result)[:200] if result else "",
            })
            print(f"[{worker_type}] Completed")

            # Store completed task result
            r.set(task_key, json.dumps({
                **task_data,
                "status": "completed",
                "result": result,
                "created_at": datetime.now().isoformat()
            }))
            return result
        except (ValueError, ConnectionError, TimeoutError, redis.exceptions.RedisError) as e:
            tracer.add_event("task_failed", {"error": str(e), "worker": worker_type})
            print(f"[{worker_type}] Failed: {e}")

            # Store failed task
            r.set(task_key, json.dumps({
                **task_data,
                "status": "failed",
                "error": str(e),
                "created_at": datetime.now().isoformat()
            }))
            return None


def run_worker(queues: list[str] = None):
    """Polling worker loop — checks Redis queues every 2 seconds."""
    if queues is None:
        queues = QUEUE_KEYS

    r = redis.from_url(settings.redis_url, protocol=2, socket_timeout=5, retry_on_timeout=True)

    print(f"Task runner listening on: {queues}")
    print("Press Ctrl+C to stop")

    while True:
        for queue_key in queues:
            try:
                task_json = r.lpop(queue_key)
                if task_json is None:
                    continue

                # Redis may return bytes; decode first
                if isinstance(task_json, bytes):
                    task_json = task_json.decode("utf-8")

                try:
                    task_data = json.loads(task_json)
                except (json.JSONDecodeError, ValueError) as e:
                    print(f"Skipping malformed task on {queue_key}: {e} — raw={task_json[:80]}")
                    continue

                if not isinstance(task_data, dict):
                    print(f"Skipping non-dict task on {queue_key}: {type(task_data).__name__} — {str(task_data)[:80]}")
                    continue

                worker_type = queue_key.replace("nexus:queue:", "") + "_worker"

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(process_job(worker_type, task_data))
                finally:
                    loop.close()
            except (ValueError, ConnectionError, TimeoutError, redis.exceptions.RedisError) as e:
                print(f"Error on {queue_key}: {e}")
                time.sleep(1)

        time.sleep(2)


if __name__ == "__main__":
    run_worker()
