"""Aggregates shadow traces into diagnostic-ready dataset format.

Includes Latency-Augmented Poset (LAP) distance computation:
  dT = alpha * topological_diff + beta * temporal_diff
"""

import json
import math
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from typing import List, Dict, Any

from nexus_core.poset.poset import Poset
from nexus_core.poset.event import Event
from nexus_core.replay.psi import PsiExecutor, trace_hash
from nexus_core.metrics.distance import dP, dT_aligned

SHADOW_LOG = Path("shadow_traces.jsonl")
PSI = PsiExecutor(seed=0)

# LAP weighting — tune alpha/beta to favour structure vs. latency
LAP_ALPHA = 0.7
LAP_BETA = 0.3


def calculate_lpe(total_elapsed: float, num_events: int) -> float:
    """Latency-per-Event: seconds per poset event.

    Rising LPE with event count → Context Bloat (LLM gets slower per step
    as conversation history grows).  Stable LPE → consistent infrastructure.
    """
    return total_elapsed / max(num_events, 1)


def process_trace(trace: Dict) -> Dict:
    """Extract LPE-relevant stats from a single shadow trace."""
    events = trace.get("poset_events", trace.get("events", []))
    total_latency = events[-1].get("timestamp_offset", 0.0) if events else 0.0
    num_events = len(events)

    return {
        "events": num_events,
        "total_latency": total_latency,
        "lpe": calculate_lpe(total_latency, num_events),
        "event_vector": [e.get("timestamp_offset", 0.0) for e in events],
    }


def load_shadow_traces() -> List[Dict]:
    """Load all shadow traces from the log."""
    if not SHADOW_LOG.exists():
        return []
    with open(SHADOW_LOG) as f:
        return [json.loads(line) for line in f]


def reconstruct_poset(trace: Dict) -> Poset:
    """Rebuild a causal poset from a shadow trace's logged events."""
    poset = Poset()
    id_map = {}

    for ev_data in trace.get("poset_events", []):
        # Remap parent IDs
        new_parents = frozenset(
            id_map[p] for p in ev_data.get("parents", [])
            if p in id_map
        )
        event = poset.append(
            event_type=ev_data["type"],
            payload={k: "" for k in ev_data.get("payload_keys", [])},
            parents=new_parents,
        )
        id_map[ev_data["id"]] = event.id

    return poset


def enrich_trace_points(trace: Dict, poset: Poset) -> Poset:
    """Add elapsed time to poset events from shadow trace metadata.

    For backward compatibility: if individual phase_elapsed isn't present
    on the events (old traces), distribute the trace's total elapsed time
    uniformly so dT_aligned still gets temporal signal.
    """
    total_elapsed = trace.get("elapsed_seconds", 0)
    num_events = max(len(poset.events), 1)
    per_event = total_elapsed / num_events

    for eid, event in poset.events.items():
        if "phase_elapsed" not in event.payload:
            event.payload["phase_elapsed"] = per_event
        if "cumulative_time" not in event.payload:
            event.payload["cumulative_time"] = per_event

    return poset


def compute_lap(poset_a: Poset, poset_b: Poset,
                events_a: List[Dict], events_b: List[Dict],
                alpha: float = LAP_ALPHA, beta: float = LAP_BETA) -> Dict[str, float]:
    """Latency-Augmented Poset distance.

    dT_lap = alpha * topological_diff + beta * temporal_diff

    - topological_diff  : normalised dP between the two posets
    - temporal_diff     : Euclidean distance between the two posets'
      normalised timestamp_offset vectors

    Returns a dict with partials so the caller can see structure vs latency.
    """
    # --- topological ---
    topo = dP(poset_a, poset_b)

    # --- temporal ---
    # Walk events in topological order so offsets are aligned by causal time.
    order_a = poset_a.topological_sort(set(poset_a.events.keys()))
    order_b = poset_b.topological_sort(set(poset_b.events.keys()))

    def _offsets(order, events):
        lookup = {e["id"]: e for e in events}
        return [lookup[eid]["timestamp_offset"] for eid in order if eid in lookup]

    offsets_a = _offsets(order_a, events_a)
    offsets_b = _offsets(order_b, events_b)

    # Normalise to [0, 1] by max offset in each trace
    def _normalise(vals):
        mx = max(vals) if vals else 1.0
        return [v / mx for v in vals] if mx > 0 else vals

    norm_a = _normalise(offsets_a)
    norm_b = _normalise(offsets_b)

    # Pad shorter vector to match length
    n = max(len(norm_a), len(norm_b))
    norm_a = (norm_a + [0.0] * n)[:n]
    norm_b = (norm_b + [0.0] * n)[:n]

    # Euclidean distance between the normalised offset vectors
    temporal = math.sqrt(sum((a - b) ** 2 for a, b in zip(norm_a, norm_b)))

    dp_norm = topo / max(len(poset_a.events) + len(poset_b.events), 1)
    lap = (alpha * dp_norm) + (beta * (temporal / n if n > 0 else 0.0))

    return {
        "dT_lap": lap,
        "topo_diff": topo,
        "temporal_diff": temporal,
        "alpha": alpha,
        "beta": beta,
    }


def aggregate_by_worker(traces: List[Dict]) -> Dict[str, List[Dict]]:
    """Group traces by worker type and compute pairwise dP/dT."""
    by_worker = defaultdict(list)

    for trace in traces:
        worker = trace.get("worker_type", "unknown")
        by_worker[worker].append(trace)

    records = []

    for worker, worker_traces in by_worker.items():
        # Only compare real traces (elapsed > 0)
        real_traces = [t for t in worker_traces if t.get("elapsed_seconds", 0) > 0]
        if len(real_traces) < 2:
            continue

        # Pairwise comparison between real traces of the same worker type
        for i in range(len(real_traces)):
            for j in range(i + 1, len(real_traces)):
                t1 = real_traces[i]
                t2 = real_traces[j]

                stats1 = process_trace(t1)
                stats2 = process_trace(t2)

                poset1 = reconstruct_poset(t1)
                poset2 = reconstruct_poset(t2)
                enrich_trace_points(t1, poset1)
                enrich_trace_points(t2, poset2)

                dp = dP(poset1, poset2)
                trace1 = PSI.replay(poset1)
                trace2 = PSI.replay(poset2)
                dt = dT_aligned(trace1["points"], trace2["points"])

                # Latency-Augmented Poset distance
                lap = compute_lap(
                    poset1, poset2,
                    events_a=t1.get("poset_events", []),
                    events_b=t2.get("poset_events", []),
                )

                records.append({
                    "worker_type": worker,
                    "trace_a": t1["trace_id"],
                    "trace_b": t2["trace_id"],
                    "title_a": t1["task_title"],
                    "title_b": t2["task_title"],
                    "events_a": stats1["events"],
                    "events_b": stats2["events"],
                    "elapsed_a": t1["elapsed_seconds"],
                    "elapsed_b": t2["elapsed_seconds"],
                    "total_latency_a": stats1["total_latency"],
                    "total_latency_b": stats2["total_latency"],
                    "lpe_a": stats1["lpe"],
                    "lpe_b": stats2["lpe"],
                    "dP": dp,
                    "dT_aligned": dt,
                    **lap,
                })

    return records


def print_summary(records: List[Dict]):
    """Print a summary of the aggregated real-world traces."""
    by_worker = defaultdict(list)
    for r in records:
        by_worker[r["worker_type"]].append(r)

    print("=" * 60)
    print("  AGGREGATED REAL-WORLD TRACE ANALYSIS")
    print("=" * 60)

    for worker, recs in sorted(by_worker.items()):
        dps = [r["dP"] for r in recs]
        dts = [r["dT_aligned"] for r in recs]
        events = [r["events_a"] for r in recs] + [r["events_b"] for r in recs]
        elapsed = [r["elapsed_a"] for r in recs] + [r["elapsed_b"] for r in recs]

        print(f"\n  {worker}:")
        print(f"    Traces compared: {len(recs)} pairs")
        print(f"    dP range: {min(dps):.1f} - {max(dps):.1f} (mean: {sum(dps)/len(dps):.1f})")
        print(f"    dT range: {min(dts):.4f} - {max(dts):.4f} (mean: {sum(dts)/len(dts):.4f})")
        print(f"    Events: {min(events)} - {max(events)} (mean: {sum(events)/len(events):.1f})")
        print(f"    Elapsed: {min(elapsed):.1f}s - {max(elapsed):.1f}s (mean: {sum(elapsed)/len(elapsed):.1f}s)")

        # LPE per record — collect from the records dict if present
        lpes = [r.get("lpe", 0.0) for r in recs if "lpe" in r]
        if lpes:
            print(f"    LPE (s/event): {min(lpes):.4f} - {max(lpes):.4f} (mean: {sum(lpes)/len(lpes):.4f})")

    # Overall gap vs synthetic
    print(f"\n  Synthetic baseline dT: ~0.003")
    all_dts = [r["dT_aligned"] for r in records]
    if all_dts:
        mean_real_dt = sum(all_dts) / len(all_dts)
        gap = mean_real_dt / 0.003 if mean_real_dt > 0 else 1
        print(f"  Mean real dT: {mean_real_dt:.4f}")
        print(f"  Real/Synthetic gap: {gap:.1f}x")
    print("=" * 60)


if __name__ == "__main__":
    traces = load_shadow_traces()
    print(f"Loaded {len(traces)} shadow traces")

    records = aggregate_by_worker(traces)
    print(f"Generated {len(records)} pairwise comparisons")

    print_summary(records)

    # Save for diagnostic reader
    with open("aggregated_traces.json", "w") as f:
        json.dump(records, f, indent=2)
    print(f"\nSaved to aggregated_traces.json")
