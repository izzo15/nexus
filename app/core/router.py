"""Task router for intent classification and routing with event emission."""

import re
import asyncio
import uuid
from typing import List, Tuple
from app.events.bus import bus, Event


# Intent patterns with confidence scoring
INTENT_PATTERNS = [
    (r"(write|generate|create|build) (a |some |an )?\w* ?(code|script|program|function|api|endpoint|app)", 
     "coding", 0.95),
    (r"(research|find|search|look up|investigate|analyze) ", 
     "research", 0.90),
    (r"(automate|automation|schedule|run|execute) ", 
     "automation", 0.85),
    (r"(what time|current time|tell the time)", 
     "time", 0.99),
    (r"(open|launch|start) (chrome|browser)", 
     "browser", 0.98),
    (r"(take |capture |make a )screenshot", 
     "screenshot", 0.97),
]


def parse_intents(text: str) -> List[Tuple[str, float]]:
    """Parse user input into ranked intent matches with confidence scores."""
    results = []
    for pattern, intent, base_confidence in INTENT_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            # Adjust confidence based on match specificity
            match_ratio = len(match.group()) / max(len(text), 1)
            confidence = min(base_confidence + (match_ratio * 0.05), 0.99)
            results.append((intent, confidence))
    return sorted(results, key=lambda x: x[1], reverse=True)


async def route(user_input: str, user_id: str = "default", trace_id: str = None) -> Tuple[str, List[Event]]:
    """
    Route user input to the appropriate handler.
    Emits events for observability.
    """
    if trace_id is None:
        trace_id = str(uuid.uuid4())
    
    # Emit request event
    await bus.publish(Event(
        type="request_received",
        data={"user": user_id, "input": user_input},
        trace_id=trace_id
    ))
    
    intents = parse_intents(user_input)
    
    if not intents:
        # No matching intent - fallback to LLM
        await bus.publish(Event(
            type="fallback_to_llm",
            data={"input": user_input},
            trace_id=trace_id
        ))
        return await _handle_llm_fallback(user_input, trace_id)
    
    # Top intent
    top_intent, confidence = intents[0]
    
    # Emit route event
    await bus.publish(Event(
        type="route_matched",
        data={
            "intent": top_intent,
            "confidence": confidence,
            "input": user_input,
            "all_intents": [{"intent": i, "confidence": c} for i, c in intents]
        },
        trace_id=trace_id
    ))
    
    # Route to handler
    if top_intent == "coding":
        return await _handle_coding(user_input, trace_id)
    elif top_intent == "research":
        return await _handle_research(user_input, trace_id)
    elif top_intent == "automation":
        return await _handle_automation(user_input, trace_id)
    elif top_intent == "time":
        from datetime import datetime
        return f"The current time is {datetime.now().strftime('%I:%M %p')}.", []
    elif top_intent == "browser":
        import os
        os.system("start chrome" if os.name == "nt" else "open -a 'Google Chrome'")
        return "Opening Chrome.", []
    elif top_intent == "screenshot":
        import pyautogui
        pyautogui.screenshot("screenshot.png")
        return "Screenshot saved.", []
    
    return await _handle_llm_fallback(user_input, trace_id)


async def _handle_coding(user_input: str, trace_id: str) -> Tuple[str, List[Event]]:
    """Handle coding requests by queuing a coding task."""
    task_id = str(uuid.uuid4())
    
    # Emit task queued event
    await bus.publish(Event(
        type="task_queued",
        data={
            "task_id": task_id,
            "worker_type": "coding_worker",
            "description": user_input,
            "status": "queued"
        },
        trace_id=trace_id
    ))
    
    return f"Coding task {task_id} has been queued.", [
        Event("task_queued", {"task_id": task_id, "worker_type": "coding_worker"}, trace_id=trace_id)
    ]


async def _handle_research(user_input: str, trace_id: str) -> Tuple[str, List[Event]]:
    """Handle research requests."""
    task_id = str(uuid.uuid4())
    await bus.publish(Event(
        type="task_queued",
        data={
            "task_id": task_id,
            "worker_type": "research_worker",
            "description": user_input,
            "status": "queued"
        },
        trace_id=trace_id
    ))
    return f"Research task {task_id} has been queued.", []


async def _handle_automation(user_input: str, trace_id: str) -> Tuple[str, List[Event]]:
    """Handle automation requests."""
    task_id = str(uuid.uuid4())
    await bus.publish(Event(
        type="task_queued",
        data={
            "task_id": task_id,
            "worker_type": "automation_worker",
            "description": user_input,
            "status": "queued"
        },
        trace_id=trace_id
    ))
    return f"Automation task {task_id} has been queued.", []


async def _handle_llm_fallback(user_input: str, trace_id: str) -> Tuple[str, List[Event]]:
    """Fallback to LLM for unclassified inputs."""
    from app.core.llm import ask_llm
    response = await ask_llm(user_input)
    return response, []