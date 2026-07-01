"""Ψ — Deterministic poset → trace replay."""

from typing import Dict, Any

from nexus_core.poset.poset import Poset
from nexus_core.metrics.distance import trace_hash


class PsiExecutor:
    """Deterministic execution kernel. Same poset always produces the same trace."""
    
    def __init__(self, seed: int = 0):
        self.seed = seed
    
    def replay(self, poset: Poset) -> Dict[str, Any]:
        """Produce a deterministic trace with timing information."""
        all_ids = set(poset.events.keys())
        order = poset.topological_sort(all_ids)
        
        points = []
        cumulative_time = 0.0
        
        for cycle, eid in enumerate(order):
            event = poset.events[eid]
            
            # Extract phase timing from payload (handle legacy string/empty values)
            phase_elapsed = float(event.payload.get("phase_elapsed") or 0)
            cumulative_time += phase_elapsed
            
            points.append({
                "cycle": cycle,
                "event_id": eid,
                "event_type": event.event_type,
                "noise_to_signal": float(len(event.payload.get("data", ""))) % 1.0,
                "locality": float(len(event.parents)) / max(len(poset.events), 1),
                "phase_elapsed": phase_elapsed,
                "cumulative_time": round(cumulative_time, 3),
            })
        
        return {
            "poset_id": poset.storage_path or "memory",
            "points": points,
            "hash": trace_hash(points),
            "seed": self.seed,
            "total_elapsed": round(cumulative_time, 3),
        }
