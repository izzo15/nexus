"""API v1 router configuration."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import json
import uuid

router = APIRouter()

# Include endpoint routers
from app.api.v1 import chat, tasks, tts, dashboard

router.include_router(chat.router, prefix="/chat", tags=["chat"])
router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
router.include_router(tts.router, prefix="/tts", tags=["tts"])
router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])

# WebSocket endpoints for real-time event streaming
@router.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    """
    WebSocket endpoint that streams all Nexus events in real time.
    Clients connect once and receive:
    - task_queued
    - task_started  
    - task_progress
    - task_completed
    - task_failed
    - request_received
    - route_matched
    - fallback_to_llm
    """
    from app.events.bus import bus, Event
    
    await websocket.accept()
    
    async def send_event(event: Event):
        try:
            await websocket.send_json({
                "type": event.type,
                "data": event.data,
                "id": event.id,
                "timestamp": event.timestamp,
                "trace_id": event.trace_id
            })
        except (ValueError, ConnectionError, TimeoutError) as e:
            pass
    
    # Subscribe to all events
    bus.subscribe("*", send_event)
    
    try:
        # Keep connection alive, accept incoming messages for chat
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                # Handle incoming chat messages via WebSocket
                if message.get("type") == "chat":
                    # Publish request event
                    trace_id = str(uuid.uuid4())
                    await bus.publish(Event(
                        type="request_received",
                        data={"user": message.get("user_id", "default"), "input": message["message"]},
                        trace_id=trace_id
                    ))
                    
                    # Process through router
                    from app.core.router import route
                    response, events = await route(message["message"], message.get("user_id", "default"), trace_id)
                    
                    await websocket.send_json({
                        "type": "response",
                        "data": {"response": response},
                        "trace_id": trace_id
                    })
            except (ValueError, ConnectionError, TimeoutError) as e:
                await websocket.send_json({
                    "type": "error",
                    "data": {"message": str(e)}
                })
    except WebSocketDisconnect:
        pass
    finally:
        # Clean up subscription
        if send_event in bus._subscribers.get("*", []):
            bus._subscribers["*"].remove(send_event)


@router.websocket("/ws/tasks/{task_id}")
async def websocket_task_stream(websocket: WebSocket, task_id: str):
    """
    WebSocket endpoint for streaming a specific task's progress.
    Clients receive events only for this task.
    """
    from app.events.bus import bus, Event
    
    await websocket.accept()
    
    async def task_event_handler(event: Event):
        if event.data.get("task_id") == task_id:
            try:
                await websocket.send_json({
                    "type": event.type,
                    "data": event.data,
                    "timestamp": event.timestamp,
                    "trace_id": event.trace_id
                })
            except (ValueError, ConnectionError, TimeoutError) as e:
                pass
    
    bus.subscribe("*", task_event_handler)
    
    try:
        while True:
            await websocket.receive_text()  # Keep alive
    except WebSocketDisconnect:
        pass
    finally:
        if task_event_handler in bus._subscribers.get("*", []):
            bus._subscribers["*"].remove(task_event_handler)


# Task inspection endpoint
@router.post("/inspect")
async def inspect_intent(request: dict):
    """
    Debug endpoint: returns what the router would do with a given input
    without actually executing it.
    """
    from app.core.router import parse_intents
    
    message = request.get("message", "")
    intents = parse_intents(message)
    
    if not intents:
        return {
            "intent": None,
            "confidence": 0.0,
            "fallback_to_llm": True,
            "all_intents": []
        }
    
    top_intent, confidence = intents[0]
    return {
        "intent": top_intent,
        "confidence": confidence,
        "fallback_to_llm": False,
        "all_intents": [{"intent": i, "confidence": c} for i, c in intents]
    }
