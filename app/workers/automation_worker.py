"""Automation worker for task processing using CrewAI with event emission."""

import asyncio
import uuid
import os
import json
from app.core.crew import run_crew
from app.events.bus import bus, Event


async def process_task(task_data: dict, tracer=None):
    """Process an automation task using CrewAI with shadow tracing."""
    title = task_data.get("title", "")
    description = task_data.get("description", "")
    worker_type = task_data.get("worker_type", "")
    prompt = f"{title}: {description}" if description else title
    trace_id = str(uuid.uuid4())
    task_id = task_data.get("id") or str(uuid.uuid4())

    try:
        await bus.publish(Event(
            type="task_queued",
            data={"task_id": task_id, "worker_type": worker_type, "description": prompt, "status": "queued"},
            trace_id=trace_id
        ))
        await bus.publish(Event(
            type="task_started",
            data={"task_id": task_id, "status": "planning", "progress": 5},
            trace_id=trace_id
        ))

        # Topology routing via external config
        from app.workers.topology_router import get_crew_type
        crew_type, agent_count = get_crew_type("automation_worker", title)
        is_lite = "lite" in crew_type

        if tracer:
            tracer.add_event("topology_shift", {
                "target": "lite_crew" if is_lite else "full_crew",
                "agents": agent_count,
                "crew_type": crew_type,
            })

        # Trace: crew execution with agent phases
        if tracer:
            tracer.add_event("crew_started", {
                "crew_type": "automation",
                "agents": ["Planner", "Builder", "Tester"]
            })

        crew_result = await run_crew(crew_type, prompt)

        if tracer:
            tracer.add_event("crew_completed", {"crew_type": crew_type})
            for agent in ["Planner", "Builder", "Tester"]:
                tracer.add_event("agent_phase_completed", {"phase": "completed", "agent": agent})

        # Save results to workspace
        workspace_dir = f"workspace/automation/{task_id}"
        os.makedirs(workspace_dir, exist_ok=True)
        with open(f"{workspace_dir}/result.json", "w") as f:
            json.dump({"task_id": task_id, "description": prompt, "crew_result": crew_result}, f)

        await bus.publish(Event(
            type="task_completed",
            data={"task_id": task_id, "status": "completed", "progress": 100,
                  "result": str(crew_result)[:200], "crew_result": crew_result},
            trace_id=trace_id
        ))

    except (ValueError, ConnectionError, TimeoutError) as e:
        await bus.publish(Event(
            type="task_failed",
            data={"task_id": task_id, "status": "failed", "error": str(e)},
            trace_id=trace_id
        ))
        raise

    return {
        "status": "completed",
        "worker_type": worker_type,
        "result": "Automation task completed.",
        "crew_result": crew_result,
        "task_id": task_id,
        "workspace": workspace_dir
    }
