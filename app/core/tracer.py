"""Core high-resolution tracer for Latency-Augmented Poset (LAP) measurements."""

import time
from typing import List, Dict, Any


class Tracer:
    """Records events with nanosecond-resolution timing relative to trace start.
    
    Uses time.perf_counter() for monotonic, high-precision timing
    unaffected by wall-clock changes or system clock adjustments.
    """

    def __init__(self, trace_id: str = ""):
        self.trace_id = trace_id
        self.start_time = time.perf_counter()
        self.events: List[Dict[str, Any]] = []

    def add_event(self, event_type: str, data: Dict[str, Any] = None):
        """Record an event with its timestamp offset from trace start."""
        if data is None:
            data = {}
        timestamp = time.perf_counter()
        elapsed = timestamp - self.start_time
        self.events.append({
            "type": event_type,
            "data": data,
            "timestamp_offset": elapsed,
        })

    def total_elapsed(self) -> float:
        """Return total elapsed time since trace started."""
        if not self.events:
            return 0.0
        return self.events[-1]["timestamp_offset"]
