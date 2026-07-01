"""Chat worker for general chat operations with event emission."""

from app.env_setup import *
import uuid
import os
import json
from app.core.llm import LLMClient
from app.core.memory import get_memory_manager
from app.core.router import parse_intents
from app.events.bus import bus, Event

memory_manager = get_memory_manager()

async def process_task(task_data: dict, tracer=None):
    """
    Process a chat task with progress events.

    Args:
        task_data: The task data containing title, description, etc.

    Returns:
        The result of the task processing
    """
    title = task_data.get("title", "")
    description = task_data.get("description", "")
    worker_type = task_data.get("worker_type", "")
    conversation_id = task_data.get("conversation_id")
    user_id = task_data.get("user_id", "default")
    
    # Generate a trace ID for this task execution
    trace_id = str(uuid.uuid4())
    task_id = task_data.get("id") or str(uuid.uuid4())
    
    prompt = f"{title}: {description}" if description else title
    
    try:
        # Emit task queued event
        await bus.publish(Event(
            type="task_queued",
            data={
                "task_id": task_id,
                "worker_type": worker_type,
                "description": prompt,
                "status": "queued"
            },
            trace_id=trace_id
        ))
        
        # Emit task started event
        await bus.publish(Event(
            type="task_started",
            data={"task_id": task_id, "status": "processing", "progress": 10},
            trace_id=trace_id
        ))
        
        llm_client = LLMClient()
        intents = parse_intents(prompt)
        intent_name = intents[0][0] if intents else "chat"
        from app.models.task import IntentType
        intent_map = {
            "coding": IntentType.CODING_AGENT,
            "research": IntentType.WEB_SEARCH,
            "automation": IntentType.AUTOMATION_AGENT,
            "chat": IntentType.CHAT,
        }
        intent = intent_map.get(intent_name, IntentType.CHAT)
        
        # Store the user message in memory
        if conversation_id:
            memory_manager.add_message(
                conversation_id=conversation_id,
                role="user",
                content=prompt,
                metadata={"worker_type": worker_type, "intent": intent.value if intent else None}
            )
        
        # Emit progress for LLM processing
        await bus.publish(Event(
            type="task_progress",
            data={"task_id": task_id, "status": "generating", "progress": 50},
            trace_id=trace_id
        ))
        
        # Generate response with memory context
        response = llm_client.generate_response(
            prompt=prompt,
            conversation_id=conversation_id,
            user_id=user_id,
            intent=intent
        )
        
        # Store the assistant response in memory
        if conversation_id:
            memory_manager.add_message(
                conversation_id=conversation_id,
                role="assistant",
                content=response,
                metadata={"worker_type": worker_type, "intent": intent.value if intent else None}
            )
        
        # Emit progress for completion
        await bus.publish(Event(
            type="task_progress",
            data={"task_id": task_id, "status": "completed", "progress": 90},
            trace_id=trace_id
        ))
        
        # Completion
        await bus.publish(Event(
            type="task_completed",
            data={
                "task_id": task_id,
                "status": "completed",
                "progress": 100,
                "result": response,
                "processed_prompt": prompt,
                "conversation_id": conversation_id
            },
            trace_id=trace_id
        ))

        # Save results to workspace
        workspace_dir = f"workspace/chat/{task_id}"
        os.makedirs(workspace_dir, exist_ok=True)
        with open(f"{workspace_dir}/result.json", "w") as f:
            json.dump({"task_id": task_id, "result": response, "intent": intent.value if intent else None}, f)

    except (ValueError, ConnectionError, TimeoutError) as e:
        # Failure
        await bus.publish(Event(
            type="task_failed",
            data={
                "task_id": task_id,
                "status": "failed",
                "error": str(e)
            },
            trace_id=trace_id
        ))
    
    return {
        "status": "completed",
        "worker_type": worker_type,
        "intent": intent.value if intent else None,
        "result": response,
        "processed_prompt": prompt,
        "conversation_id": conversation_id
    }
