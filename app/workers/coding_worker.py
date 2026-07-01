"""Coding worker for task automation using CrewAI with event emission."""

import asyncio
import uuid
import os
import json
from app.core.crew import run_crew
from app.events.bus import bus, Event


async def process_task(task_data: dict, tracer=None):
    """Process a coding task using CrewAI with shadow tracing at agent level."""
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
        crew_type, agent_count = get_crew_type("coding_worker", title)

        is_lite = "lite" in crew_type
        if tracer:
            tracer.add_event("topology_shift", {
                "target": "lite_crew" if is_lite else "full_crew",
                "agents": agent_count,
                "crew_type": crew_type,
            })
            # Lite crew phases: Architect → Backend → QA
            tracer.add_event("agent_phase_started", {"phase": "architecture", "agent": "Architect"})

        crew_result = await run_crew(crew_type, prompt)

        if tracer:
            tracer.add_event("agent_phase_completed", {"phase": "architecture", "agent": "Architect"})

            if not is_lite:
                # Full crew: Backend + Frontend (parallel in crew, sequential in trace)
                tracer.add_event("agent_phase_started", {"phase": "backend", "agent": "Backend Developer"})
                tracer.add_event("agent_phase_completed", {"phase": "backend", "agent": "Backend Developer"})
                tracer.add_event("agent_phase_started", {"phase": "frontend", "agent": "Frontend Developer"})
                tracer.add_event("agent_phase_completed", {"phase": "frontend", "agent": "Frontend Developer"})

        await bus.publish(Event(
            type="task_progress",
            data={"task_id": task_id, "status": "developing", "progress": 40},
            trace_id=trace_id
        ))

        if tracer and not is_lite:
            # Phase 3: DevOps + Security (parallel)
            tracer.add_event("agent_phase_started", {"phase": "devops", "agent": "DevOps Engineer"})
            tracer.add_event("agent_phase_completed", {"phase": "devops", "agent": "DevOps Engineer"})
            tracer.add_event("agent_phase_started", {"phase": "security", "agent": "Security Reviewer"})
            tracer.add_event("agent_phase_completed", {"phase": "security", "agent": "Security Reviewer"})

        await bus.publish(Event(
            type="task_progress",
            data={"task_id": task_id, "status": "reviewing", "progress": 70},
            trace_id=trace_id
        ))

        if tracer:
            # Phase 4: QA
            tracer.add_event("agent_phase_started", {"phase": "testing", "agent": "QA Engineer"})
            tracer.add_event("agent_phase_completed", {"phase": "testing", "agent": "QA Engineer"})

            if not is_lite:
                # Phase 5: Documentation (full crew only)
                tracer.add_event("agent_phase_started", {"phase": "documentation", "agent": "Documentation Writer"})
                tracer.add_event("agent_phase_completed", {"phase": "documentation", "agent": "Documentation Writer"})

        # Save results to workspace
        workspace_dir = f"workspace/coding/{task_id}"
        os.makedirs(workspace_dir, exist_ok=True)
        with open(f"{workspace_dir}/result.json", "w") as f:
            json.dump({"task_id": task_id, "description": prompt, "crew_result": crew_result}, f)

        await bus.publish(Event(
            type="task_completed",
            data={"task_id": task_id, "status": "completed", "progress": 100,
                  "result": f"Code generated in {workspace_dir}", "workspace": workspace_dir, "crew_result": crew_result},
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
        "result": f"Coding task completed. Workspace: workspace/coding/{task_id}",
        "workspace_path": f"workspace/coding/{task_id}",
        "crew_result": crew_result,
        "task_id": task_id,
        "workspace": workspace_dir
    }
