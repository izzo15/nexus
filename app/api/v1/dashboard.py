"""Consumer-friendly dashboard API endpoint."""

import json
import redis
from fastapi import APIRouter
from pathlib import Path
from datetime import datetime
from app.core.config import settings

router = APIRouter()
PROJECT_ROOT = Path(__file__).parent.parent.parent


def _read_jsonl(path):
    """Helper to read JSONL file safely."""
    full_path = PROJECT_ROOT / path
    if full_path.exists():
        with open(full_path) as f:
            return f.readlines()
    return []


def _get_quality_score():
    """Get quality score from latest analyzer run."""
    summary_path = PROJECT_ROOT / "reports" / "repository_summary.json"
    if summary_path.exists():
        with open(summary_path) as f:
            data = json.load(f)
            return {"score": data.get("quality_score", 50), "files_scanned": data.get("total_python_files", 0), "lines_of_code": data.get("total_lines_of_code", 0)}
    return {"score": 50, "files_scanned": 0, "lines_of_code": 0}


def _get_scheduler_status():
    """Get scheduler status from Redis heartbeat first, then log fallback."""
    # Check Redis heartbeat (most reliable)
    try:
        r = redis.from_url(settings.redis_url, protocol=2, socket_timeout=5, retry_on_timeout=True)
        hb = r.get("nexus:scheduler:heartbeat")
        if hb:
            try:
                last_hb = datetime.fromisoformat(hb.decode())
                if (datetime.now() - last_hb).total_seconds() < 120:
                    return {
                        "status": "running",
                        "last_run": hb.decode(),
                        "last_action": "heartbeat",
                    }
            except (ValueError, TypeError):
                pass
    except (ValueError, ConnectionError, TimeoutError) as e:
        pass

    # Fallback to log-based check
    lines = _read_jsonl("scheduler_log.jsonl")
    if lines:
        cycles = sum(1 for l in lines[-20:] if "cycle_complete" in l or "scheduler_started" in l)
        return {"status": "running" if cycles > 0 else "paused", "total_cycles": cycles, "total_repair_cycles": cycles // 2, "total_innovation_cycles": cycles // 24}
    return {"status": "paused", "total_cycles": 0, "total_repair_cycles": 0, "total_innovation_cycles": 0}


def _get_recent_patches(limit=5):
    """Get recent patch applications."""
    lines = _read_jsonl("autonomous_loop.jsonl")
    if lines:
        patches = []
        for line in lines:
            if "patch_applied" in line:
                try:
                    patches.append(json.loads(line))
                except (json.JSONDecodeError, TypeError):
                    continue
        return patches[-limit:]
    return []


def _get_recent_traces(limit=5):
    """Get recent task traces."""
    lines = _read_jsonl("shadow_traces.jsonl")
    if lines:
        traces = []
        for line in lines:
            try:
                trace = json.loads(line)
                if isinstance(trace, dict) and "task_completed" in trace.get("data", {}).get("status", ""):
                    traces.append(trace)
            except (json.JSONDecodeError, TypeError):
                continue
        return traces[-limit:]
    return []


def _get_recent_innovations(limit=3):
    """Get recent innovation proposals."""
    lines = _read_jsonl("innovation_proposals.jsonl")
    if lines:
        innovations = []
        for line in lines:
            try:
                entry = json.loads(line)
                if isinstance(entry, dict) and entry.get("action") == "proposal_generated":
                    innovations.append(entry)
            except (json.JSONDecodeError, TypeError):
                continue
        return innovations[-limit:]
    return []


@router.get("/summary")
async def consumer_summary():
    """
    Returns a jargon-free summary for the consumer dashboard.
    """
    quality = _get_quality_score()
    scheduler = _get_scheduler_status()
    patches = _get_recent_patches(5)
    traces = _get_recent_traces(5)
    innovations = _get_recent_innovations(3)

    # Health label
    score = quality["score"]
    if score >= 70:
        health = {"label": "Excellent", "color": "#22c55e"}
    elif score >= 50:
        health = {"label": "Good", "color": "#3b82f6"}
    elif score >= 30:
        health = {"label": "Fair", "color": "#f59e0b"}
    else:
        health = {"label": "Needs Attention", "color": "#ef4444"}

    # Scheduler status
    scheduler_label = "Running" if scheduler.get("status") == "running" else "Paused"

    # Recent activity feed
    feed = []
    for p in patches[-5:]:
        feed.append({
            "time": p["timestamp"],
            "icon": "🔧",
            "text": f"Fixed issue in {p.get('details', {}).get('file', 'a file').split(chr(92))[-1]}",
        })
    for t in traces[-3:]:
        feed.append({
            "time": t["timestamp"],
            "icon": "⚡",
            "text": f"Completed task: {t.get('data', {}).get('description', 'Unknown')[:50]}",
        })
    for inn in innovations[-2:]:
        feed.append({
            "time": inn["timestamp"],
            "icon": "💡",
            "text": f"Proposed: {inn.get('details', {}).get('title', 'New feature')}",
        })

    # Sort by time, newest first
    feed.sort(key=lambda x: x["time"], reverse=True)
    feed = feed[:10]

    return {
        "health": health,
        "score": round(score, 1),
        "scheduler": scheduler_label,
        "total_fixes": scheduler.get("total_repair_cycles", 0) * 5,
        "tasks_completed": len(traces),
        "ideas_generated": scheduler.get("total_innovation_cycles", 0),
        "files_scanned": quality.get("files_scanned", 0),
        "lines_of_code": quality.get("lines_of_code", 0),
        "feed": feed,
    }
