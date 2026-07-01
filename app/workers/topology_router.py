"""Topology router — loads external config to select lite vs full crews."""

import json
from pathlib import Path
from typing import Tuple, Optional

_CONFIG_PATH = Path(__file__).parent / "router_config.json"


def _load_config() -> dict:
    """Load the router configuration from JSON."""
    if _CONFIG_PATH.exists():
        with open(_CONFIG_PATH) as f:
            return json.load(f)
    return {}


def get_crew_type(worker_type: str, task_title: str) -> Tuple[str, Optional[int]]:
    """
    Determine which crew to use based on task keywords.

    Args:
        worker_type: The worker type (e.g., 'coding_worker')
        task_title: The task title to check against keywords

    Returns:
        (crew_type, agent_count) — e.g., ('coding_lite', 2) or ('coding', 7)
    """
    config = _load_config()
    worker_config = config.get(worker_type, {})

    if not worker_config:
        return worker_type.replace("_worker", ""), None

    title_lower = task_title.lower()
    lite_keywords = worker_config.get("lite_keywords", [])
    full_keywords = worker_config.get("full_keywords", [])

    if any(kw in title_lower for kw in lite_keywords):
        return (
            worker_config.get("lite_crew_type", worker_type.replace("_worker", "")),
            worker_config.get("lite_agents"),
        )

    if full_keywords and any(kw in title_lower for kw in full_keywords):
        return (
            worker_config.get("full_crew_type", worker_type.replace("_worker", "")),
            worker_config.get("full_agents"),
        )

    return (
        worker_config.get("full_crew_type", worker_type.replace("_worker", "")),
        worker_config.get("full_agents"),
    )


def reload_config():
    """Force reload of config (useful for hot-reloading)."""
    pass
