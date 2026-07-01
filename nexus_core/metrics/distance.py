"""Metric space over causal posets — dP, dT, and trace hashing."""

import hashlib
import json
from typing import Dict

from nexus_core.poset.poset import Poset


def _payload_fingerprint(payload: dict) -> str:
    """Stable string fingerprint for payload comparison."""
    return json.dumps(payload, sort_keys=True)[:50]


def _event_key(event) -> tuple:
    """Structural key: (type, payload fingerprint). ID-independent."""
    return (event.event_type, _payload_fingerprint(event.payload))


def dP(original: Poset, perturbed: Poset) -> float:
    """Causal edit distance. Compares by structural role, not event ID.
    
    Costs:
    - Insert/delete event (by structural type): 1.0
    - Add/remove parent edge: 0.5
    Payload mutations are reflected in the type-key, so they count as
    a delete+insert of the old/new structural variant.
    """
    # Count events by structural key
    orig_counts = {}
    for e in original.events.values():
        key = _event_key(e)
        orig_counts[key] = orig_counts.get(key, 0) + 1
    
    pert_counts = {}
    for e in perturbed.events.values():
        key = _event_key(e)
        pert_counts[key] = pert_counts.get(key, 0) + 1
    
    cost = 0.0
    all_keys = set(orig_counts.keys()) | set(pert_counts.keys())
    for key in all_keys:
        orig_n = orig_counts.get(key, 0)
        pert_n = pert_counts.get(key, 0)
        cost += abs(orig_n - pert_n) * 1.0
    
    # Edge structure differences (approximate, by parent-count distribution)
    orig_edges = sum(len(e.parents) for e in original.events.values())
    pert_edges = sum(len(e.parents) for e in perturbed.events.values())
    cost += abs(orig_edges - pert_edges) * 0.5
    
    return cost


def trace_hash(points: list) -> str:
    """Cryptographic hash of a trace for determinism verification."""
    content = json.dumps([
        {"c": p.get("cycle", 0), "n": p.get("noise_to_signal", 0), "l": p.get("locality", 0)}
        for p in points
    ], sort_keys=True)
    return hashlib.sha256(content.encode()).hexdigest()


def dT_aligned(points1: list, points2: list) -> float:
    """Mean squared error over aligned trace points, weighted by timing."""
    n = max(len(points1), len(points2))
    if n == 0:
        return 0.0
    
    acc = 0.0
    for i in range(n):
        p1 = points1[i] if i < len(points1) else points1[-1]
        p2 = points2[i] if i < len(points2) else points2[-1]
        
        # Structural difference
        acc += (p1.get("noise_to_signal", 0) - p2.get("noise_to_signal", 0)) ** 2
        acc += (p1.get("locality", 0) - p2.get("locality", 0)) ** 2
        
        # Temporal difference: prefer phase_elapsed, fall back to cumulative_time
        t1 = float(p1.get("phase_elapsed") or p1.get("cumulative_time") or 0)
        t2 = float(p2.get("phase_elapsed") or p2.get("cumulative_time") or 0)
        acc += (t1 - t2) ** 2 * 0.01  # Scale: 1 second difference = 0.01 dT units
    
    return acc / n
