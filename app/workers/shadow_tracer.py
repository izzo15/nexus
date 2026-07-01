"""Shadow Tracer — captures dP/dT/LAP metrics from real task execution.

Wraps the existing task runner to log causal structure, trace distance,
and latency-augmented timing alongside every real task.

Non-invasive: uses a context manager. Zero impact on task execution.
"""

import json
import uuid
import time
from pathlib import Path
from typing import Dict, Any, Optional
from contextlib import contextmanager
from datetime import datetime

from app.core.tracer import Tracer
from nexus_core.poset.poset import Poset
from nexus_core.poset.event import Event
from nexus_core.replay.psi import PsiExecutor
from nexus_core.metrics.distance import dP, dT_aligned


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SHADOW_LOG_PATH = Path("shadow_traces.jsonl")
PSI_EXECUTOR = PsiExecutor(seed=0)  # Fixed seed for deterministic replay


# ---------------------------------------------------------------------------
# Poset Builder — converts task execution events into causal posets
# with latency data embedded in payloads
# ---------------------------------------------------------------------------

class PosetBuilder:
    """Builds a causal poset from task execution events with phase timing."""

    def __init__(self, tracer: Tracer):
        self.tracer = tracer
        self.poset = Poset()
        self.event_ids: Dict[str, str] = {}  # logical event name → poset event ID
        self.last_event_id: Optional[str] = None
        self.phase_times: Dict[str, float] = {}  # phase_name → elapsed_seconds
        self._current_phase_start: Optional[float] = None
        self._current_phase_name: Optional[str] = None

    def add_event(self, event_type: str, payload: Dict[str, Any] = None,
                  parents: list = None) -> str:
        """Add an event with timing information."""
        if payload is None:
            payload = {}

        # If we're ending a phase, record its elapsed time
        if self._current_phase_name and event_type in ("agent_phase_completed", "crew_completed", "task_completed"):
            elapsed = time.time() - self._current_phase_start
            self.phase_times[self._current_phase_name] = round(elapsed, 3)
            payload["phase_elapsed"] = elapsed
            payload["phase_name"] = self._current_phase_name
            self._current_phase_name = None
            self._current_phase_start = None

        # If we're starting a new phase, mark the start time
        if event_type in ("agent_phase_started", "crew_started", "task_started"):
            phase_name = payload.get("phase", payload.get("agent", event_type))
            self._current_phase_name = phase_name
            self._current_phase_start = time.time()

        # Determine causal parents
        parent_ids = set()
        if parents:
            for p in parents:
                if p in self.event_ids:
                    parent_ids.add(self.event_ids[p])
        elif self.last_event_id:
            parent_ids.add(self.last_event_id)

        # Stash the current timing BEFORE we append.
        # Tracer.add_event() appends to self.events and returns None,
        # so we read the timestamp from the last recorded event.
        lap_ts = time.time()
        if self.tracer is not None:
            self.tracer.add_event(event_type, payload)
            if self.tracer.events:
                lap_ts = self.tracer.events[-1].get("timestamp_offset", lap_ts)

        # Embed timing into the poset event payload so reconstruct_poset
        # can recover it downstream (enables LAP distance).
        enriched_payload = dict(payload)
        enriched_payload["_lap_timestamp"] = lap_ts

        event = self.poset.append(
            event_type=event_type,
            payload=enriched_payload,
            parents=frozenset(parent_ids),
        )
        self.last_event_id = event.id
        return event.id

    def mark_event(self, name: str, event_id: str):
        """Associate a logical name with a poset event ID for later reference."""
        self.event_ids[name] = event_id

    def get_poset(self) -> Poset:
        return self.poset


# ---------------------------------------------------------------------------
# Shadow Tracer
# ---------------------------------------------------------------------------

@contextmanager
def trace_task(task_data: Dict[str, Any]):
    """Context manager that wraps a task execution with causal tracing.

    On exit, the tracer:
    1. Builds a causal poset from the recorded events (with embedded timing)
    2. Replays it through Ψ to produce a deterministic trace
    3. Computes trace hash for determinism verification
    4. Appends the record to shadow_traces.jsonl
    """
    tracer = Tracer(trace_id=task_data.get("title", "unknown"))
    start_time = time.perf_counter()
    builder = PosetBuilder(tracer)

    # Record the task_queued event as the root — through the builder
    # so it lands in both the tracer (for timing) and the poset (for structure)
    try:
        builder.add_event("task_queued", {
            "title": task_data.get("title", ""),
            "description": task_data.get("description", ""),
            "worker_type": task_data.get("worker_type", ""),
        })
    except Exception:
        # Poset may not be ready yet — proceed anyway
        pass

    try:
        yield builder
    finally:
        elapsed = time.perf_counter() - start_time

        # Build poset and replay
        poset = builder.get_poset()
        trace = PSI_EXECUTOR.replay(poset)
        trace_hash_val = trace["hash"]

        # Build record — include full event list with timing for LAP
        record = {
            "trace_id": str(uuid.uuid4())[:8],
            "timestamp": datetime.now().isoformat(),
            "task_title": task_data.get("title", ""),
            "worker_type": task_data.get("worker_type", ""),
            "num_events": len(poset.events),
            "trace_points": len(trace["points"]),
            "trace_hash": trace_hash_val,
            "elapsed_seconds": round(elapsed, 3),
            "total_latency": tracer.total_elapsed(),
            "poset_events": [
                {
                    "id": eid,
                    "type": ev.event_type,
                    "parents": list(ev.parents),
                    "payload_keys": list(ev.payload.keys()),
                    "timestamp_offset": ev.payload.get("_lap_timestamp", 0.0),
                }
                for eid, ev in poset.events.items()
            ],
        }

        # Append to shadow log
        with open(SHADOW_LOG_PATH, "a") as f:
            f.write(json.dumps(record) + "\n")


# ---------------------------------------------------------------------------
# Diff Tool — compare two shadow traces
# ---------------------------------------------------------------------------

def diff_traces(trace_id_a: str, trace_id_b: str) -> Dict[str, Any]:
    """Compare two shadow traces by loading their posets and computing dP and dT."""
    records = []
    if SHADOW_LOG_PATH.exists():
        with open(SHADOW_LOG_PATH) as f:
            for line in f:
                r = json.loads(line)
                records.append(r)

    a = next((r for r in records if r["trace_id"] == trace_id_a), None)
    b = next((r for r in records if r["trace_id"] == trace_id_b), None)

    if not a or not b:
        return {"error": "Trace not found", "a_found": a is not None, "b_found": b is not None}

    # Rebuild posets from the logged events
    poset_a = Poset()
    for ev in a["poset_events"]:
        poset_a.events[ev["id"]] = Event(
            id=ev["id"],
            event_type=ev["type"],
            parents=frozenset(ev["parents"]),
            payload={k: "" for k in ev["payload_keys"]},
        )

    poset_b = Poset()
    for ev in b["poset_events"]:
        poset_b.events[ev["id"]] = Event(
            id=ev["id"],
            event_type=ev["type"],
            parents=frozenset(ev["parents"]),
            payload={k: "" for k in ev["payload_keys"]},
        )

    dp = dP(poset_a, poset_b)
    trace_a = PSI_EXECUTOR.replay(poset_a)
    trace_b = PSI_EXECUTOR.replay(poset_b)
    dt = dT_aligned(trace_a["points"], trace_b["points"])

    return {
        "dP": dp,
        "dT_aligned": dt,
        "trace_a_hash": trace_a["hash"],
        "trace_b_hash": trace_b["hash"],
        "a_title": a["task_title"],
        "b_title": b["task_title"],
        "a_events": len(poset_a.events),
        "b_events": len(poset_b.events),
    }


# ---------------------------------------------------------------------------
# Integration with the task runner
# ---------------------------------------------------------------------------

def wrap_task_runner():
    """Example: how to wrap the existing task runner with shadow tracing.

    Add to your task_runner.py process_job function:

        from app.workers.shadow_tracer import trace_task

        async def process_job(worker_type, task_data):
            with trace_task(task_data) as tracer:
                # Existing processing logic...
                tracer.add_event("task_started", {"worker": worker_type})

                # ... do work ...

                tracer.add_event("task_completed", {"status": "completed"})
    """
    pass


if __name__ == "__main__":
    # Quick smoke test
    task = {"title": "smoke test", "description": "verify shadow tracer works", "worker_type": "test"}

    with trace_task(task) as tracer:
        tracer.add_event("code_generated", {"code": "print('hello')"})
        tracer.add_event("validation_passed", {"valid": True})
        tracer.add_event("task_completed", {"status": "completed"})

    print(f"Shadow trace written to {SHADOW_LOG_PATH}")
    print(f"File size: {SHADOW_LOG_PATH.stat().st_size} bytes")
