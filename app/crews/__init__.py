"""CrewAI crews package — refactored from app/core/crew.py."""

from app.env_setup import *   # first line

from typing import Dict, Any

from app.crews.coding import create_coding_crew, create_lite_coding_crew
from app.crews.research import create_research_crew
from app.crews.automation import create_automation_crew, create_automation_lite_crew
from app.crews.data_analysis import create_data_analysis_crew
from app.crews.innovation import create_innovation_crew


async def run_crew(crew_type: str, task_description: str) -> Dict[str, Any]:
    """Run a crew of the specified type for the given task description."""

    crew_map = {
        "coding": create_coding_crew,
        "coding_lite": create_lite_coding_crew,
        "research": create_research_crew,
        "automation": create_automation_crew,
        "automation_lite": create_automation_lite_crew,
        "data_analysis": create_data_analysis_crew,
        "innovation": create_innovation_crew,
    }

    if crew_type not in crew_map:
        raise ValueError(f"Unknown crew type: {crew_type}. Available: {list(crew_map.keys())}")

    crew = crew_map[crew_type](task_description)
    try:
        result = await crew.kickoff_async()
    except (ValueError, ConnectionError, TimeoutError) as e:
        # Return a graceful error instead of crashing
        return {
            "task_type": crew_type,
            "task_description": task_description,
            "crew_result": f"Crew failed: {e}",
            "error": str(e),
        }

    return {
        "task_type": crew_type,
        "task_description": task_description,
        "crew_result": str(result)
    }
