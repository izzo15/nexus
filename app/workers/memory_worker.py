"""Memory worker for memory system operations with event emission."""

import asyncio
import uuid
import json
import logging
import os
from app.core.memory import get_memory_manager
from app.events.bus import bus, Event


async def process_task(task_data: dict):
    """
    Process a memory task with progress events.

    Args:
        task_data: The task data containing operation type and parameters.

    Returns:
        The result of the task processing
    """
    # Extract task details
    title = task_data.get("title", "")
    description = task_data.get("description", "")
    worker_type = task_data.get("worker_type", "")
    
    # Generate a trace ID for this task execution
    trace_id = str(uuid.uuid4())
    task_id = task_data.get("id") or str(uuid.uuid4())
    
    # Combine title and description for processing
    prompt = f"{title}: {description}" if description else title
    
    # Parse operation from task data
    operation = task_data.get("operation", "").lower()
    params = task_data.get("params", {})
    
    memory_manager = get_memory_manager()
    result = None
    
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
            data={"task_id": task_id, "status": "starting", "progress": 5},
            trace_id=trace_id
        ))
        
        # Emit progress for operation start
        await bus.publish(Event(
            type="task_progress",
            data={"task_id": task_id, "status": f"processing_{operation}", "progress": 25},
            trace_id=trace_id
        ))
        
        if operation == "add_message":
            conversation_id = params.get("conversation_id")
            role = params.get("role", "user")
            content = params.get("content", prompt)
            metadata = params.get("metadata")
            
            if conversation_id:
                success = memory_manager.add_message(
                    conversation_id=conversation_id,
                    role=role,
                    content=content,
                    metadata=metadata
                )
                result = {"success": success, "message": "Message added to conversation"}
            else:
                result = {"error": "conversation_id is required for add_message operation"}
                
        elif operation == "get_history":
            conversation_id = params.get("conversation_id")
            limit = params.get("limit")
            offset = params.get("offset", 0)
            
            if conversation_id:
                history = memory_manager.get_conversation_history(
                    conversation_id=conversation_id,
                    limit=limit,
                    offset=offset
                )
                result = {"history": history, "count": len(history)}
            else:
                result = {"error": "conversation_id is required for get_history operation"}
                
        elif operation == "get_context":
            conversation_id = params.get("conversation_id")
            max_messages = params.get("max_messages", 10)
            
            if conversation_id:
                context = memory_manager.get_recent_conversation_context(
                    conversation_id=conversation_id,
                    max_messages=max_messages
                )
                result = {"context": context, "count": len(context)}
            else:
                result = {"error": "conversation_id is required for get_context operation"}
                
        elif operation == "set_preference":
            user_id = params.get("user_id", "default")
            key = params.get("key")
            value = params.get("value")
            expire = params.get("expire")
            
            if key is not None and value is not None:
                success = memory_manager.set_user_preference(
                    user_id=user_id,
                    key=key,
                    value=value,
                    expire=expire
                )
                result = {"success": success, "message": f"Preference '{key}' set for user {user_id}"}
            else:
                result = {"error": "key and value are required for set_preference operation"}
                
        elif operation == "get_preference":
            user_id = params.get("user_id", "default")
            key = params.get("key")
            default = params.get("default")
            
            if key is not None:
                value = memory_manager.get_user_preference(
                    user_id=user_id,
                    key=key,
                    default=default
                )
                result = {"key": key, "value": value}
            else:
                # Return all preferences
                preferences = memory_manager.get_all_user_preferences(user_id=user_id)
                result = {"preferences": preferences}
                
        elif operation == "set_context":
            context_id = params.get("context_id")
            data = params.get("data")
            expire = params.get("expire")
            
            if context_id and data is not None:
                success = memory_manager.set_context(
                    context_id=context_id,
                    data=data,
                    expire=expire
                )
                result = {"success": success, "message": f"Context '{context_id}' set"}
            else:
                result = {"error": "context_id and data are required for set_context operation"}
                
        elif operation == "get_context":
            context_id = params.get("context_id")
            
            if context_id:
                context = memory_manager.get_context(context_id=context_id)
                if context is not None:
                    result = {"context": context}
                else:
                    result = {"error": f"Context '{context_id}' not found"}
            else:
                result = {"error": "context_id is required for get_context operation"}
                
        elif operation == "clear_conversation":
            conversation_id = params.get("conversation_id")
            
            if conversation_id:
                success = memory_manager.clear_conversation(conversation_id=conversation_id)
                result = {"success": success, "message": f"Conversation '{conversation_id}' cleared"}
            else:
                result = {"error": "conversation_id is required for clear_conversation operation"}
                
        elif operation == "search_conversations":
            query = params.get("query", prompt)
            user_id = params.get("user_id", "default")
            limit = params.get("limit", 10)
            
            if query:
                results = memory_manager.search_conversations(
                    query=query,
                    user_id=user_id,
                    limit=limit
                )
                result = {"results": results, "count": len(results)}
            else:
                result = {"error": "query is required for search_conversations operation"}
                
        else:
            # Default behavior: store the prompt as a message and get conversation context
            conversation_id = params.get("conversation_id", f"default_{hash(prompt) % 10000}")
            user_id = params.get("user_id", "default")
            
            # Emit progress for storing message
            await bus.publish(Event(
                type="task_progress",
                data={"task_id": task_id, "status": "storing_message", "progress": 50},
                trace_id=trace_id
            ))
            
            # Store user message
            memory_manager.add_message(
                conversation_id=conversation_id,
                role="user",
                content=prompt,
                metadata={"worker_type": worker_type}
            )
            
            # Emit progress for getting context
            await bus.publish(Event(
                type="task_progress",
                data={"task_id": task_id, "status": "getting_context", "progress": 75},
                trace_id=trace_id
            ))
            
            # Get conversation context
            context = memory_manager.get_recent_conversation_context(
                conversation_id=conversation_id,
                max_messages=10
            )
            
            result = {
                "conversation_id": conversation_id,
                "context": context,
                "stored_message": True
            }
        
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
                "result": result
            },
            trace_id=trace_id
        ))
        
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
        logger = logging.getLogger(__name__)
        logger.error(f"Error in memory worker: {e}")
        raise  # Re-raise the exception so the caller knows it failed
    
        # Format response similar to other workers
        workspace_dir = f"workspace/memory/{task_id}"
        os.makedirs(workspace_dir, exist_ok=True)
        with open(f"{workspace_dir}/result.json", "w") as f:
            json.dump({"task_id": task_id, "operation": operation, "result": result}, f)

        return {
        "status": "completed" if "error" not in result else "failed",
        "worker_type": worker_type,
        "operation": operation,
        "result": result,
        "processed_prompt": prompt
    }
