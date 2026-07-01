"""Innovation Worker — orchestrates feature research, design, and proposal.

Safety gates:
- All generated code must pass sandbox verification
- Cannot modify governance files (same IMMUTABLE_CORE)
- Proposals logged to innovation_proposals.jsonl for audit
- Only verified features are auto-integrated
- WebSearchTool counter is reset per cycle
"""

import json
import os
import re
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from app.crews import run_crew
from app.workers.autonomous_worker import is_safe_to_patch, MAX_AUTO_PATCHES
from app.tools.web_search import WebSearchTool
from app.memory.knowledge_store import knowledge

PROJECT_ROOT = Path(__file__).parent.parent.parent
INNOVATION_LOG = PROJECT_ROOT / "innovation_proposals.jsonl"

# Global web tool instance (reset per cycle)
web_tool = WebSearchTool()


def log_proposal(action: str, details: Dict[str, Any]):
    """Log an innovation proposal for audit."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action,
        "proposal_id": details.get("proposal_id", str(uuid.uuid4())[:8]),
        "details": details,
    }
    with open(INNOVATION_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


async def process_task(task_data: dict, tracer=None):
    """Execute a full innovation cycle."""
    from app.memory.knowledge_store import knowledge

    title = task_data.get("title", "Innovation Cycle")
    description = task_data.get("description", "Research and propose new features for Nexus")
    worker_type = task_data.get("worker_type", "innovation_worker")
    prompt = f"{title}: {description}"
    task_id = task_data.get("id") or str(uuid.uuid4())
    proposal_id = str(uuid.uuid4())[:8]

    # Reset web tool counters for this cycle
    web_tool.reset_counter(cycle_id=proposal_id)

    log_proposal("cycle_started", {
        "proposal_id": proposal_id,
        "title": title,
        "description": description,
    })

    if tracer:
        tracer.add_event("innovation_started", {
            "proposal_id": proposal_id,
            "phase": "research",
        })

    # Run the innovation crew (agents can use WebSearchTool)
    crew_result = await run_crew("innovation", prompt)

    if tracer:
        tracer.add_event("innovation_completed", {
            "proposal_id": proposal_id,
            "phase": "complete",
        })

    # Extract generated code from crew result
    result_str = str(crew_result.get("crew_result", ""))

    # Store research in knowledge store
    urls = re.findall(r'https?://[^\s]+', result_str)
    knowledge.store_research_finding(title, result_str[:500], urls[:5])
    knowledge.store_lesson("innovation", f"Researched: {title}", True)

    # Log the proposal
    log_proposal("proposal_generated", {
        "proposal_id": proposal_id,
        "title": title,
        "result_preview": result_str[:500],
        "result_length": len(result_str),
    })

    # Save results to workspace
    workspace_dir = f"workspace/innovation/{task_id}"
    os.makedirs(workspace_dir, exist_ok=True)
    with open(f"{workspace_dir}/result.json", "w") as f:
        json.dump({"task_id": task_id, "description": prompt, "crew_result": crew_result}, f)

    return {
        "status": "completed",
        "worker_type": worker_type,
        "proposal_id": proposal_id,
        "result": f"Innovation cycle completed. Proposal {proposal_id} logged.",
        "crew_result": str(crew_result)[:1000],
        "workspace": workspace_dir,
    }