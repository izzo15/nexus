"""Minimal experiment harness — generates controlled perturbations and measures dP → dT.

Refined with depth_factor and width_factor for structural sensitivity analysis.
"""

import json
import uuid
import random
from pathlib import Path
from typing import List, Dict, FrozenSet, Callable

from nexus_core.poset.poset import Poset
from nexus_core.replay.psi import PsiExecutor
from nexus_core.metrics.distance import dP, dT_aligned


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

KAPPA_CLASSES = ["payload", "drop_leaf", "drop_subtree", "deep_subtree", "duplicate"]
R_SHELLS = [0.5, 1.0, 2.0, 5.0, 10.0]
SAMPLES_PER_SHELL = 10

# Structural configurations for base posets
# (depth_factor, width_factor) — controls whether the poset is deep/chained or wide/branching
POSET_CONFIGS = [
    (0.5, 0.5),   # Shallow + narrow → should populate the 0.5 shell
    (1.0, 1.0),   # Balanced baseline
    (2.0, 1.0),   # Deep chains → tests sequential dependency bottleneck
    (1.0, 2.0),   # Wide branching → tests concurrency overhead
    (2.0, 2.0),   # Deep + wide → maximum structural complexity
]


# ---------------------------------------------------------------------------
# Base Poset Generator
# ---------------------------------------------------------------------------

def generate_base_poset(
    p0_id: str,
    num_events: int = 20,
    seed: int = 42,
    depth_factor: float = 1.0,
    width_factor: float = 1.0,
) -> Poset:
    """Generate a synthetic base poset with controllable structure.

    Parameters
    ----------
    depth_factor : float
        Higher values create deeper chains (events parent the immediate next event).
        Lower values allow parents to be picked from further back in history.
    width_factor : float
        Higher values create more parallel branches (events have more parents,
        and more root events exist).
    """
    rng = random.Random(seed)
    poset = Poset()

    # Root events — width_factor controls how many independent starting points
    num_roots = max(1, int(3 * width_factor))
    root_ids = []
    for i in range(num_roots):
        event = poset.append(
            "task_queued",
            {"description": f"Task {i}", "data": f"root_{i}"}
        )
        root_ids.append(event.id)

    # Build the rest of the poset
    frontier = list(root_ids)  # Current leaves available as parents

    for i in range(num_roots, num_events):
        # How many parents? Width factor controls branching
        num_parents = max(1, min(int(2 * width_factor), len(frontier)))

        # Depth factor controls how far back in the frontier we pick from.
        # depth_factor=2.0 → only the most recent events (creates chains)
        # depth_factor=0.5 → can pick from anywhere in the frontier (creates DAG structure)
        pool_size = max(1, int(len(frontier) / depth_factor))
        candidate_pool = frontier[-pool_size:]

        # Safety: ensure we don't request more parents than available
        num_parents = min(num_parents, len(candidate_pool))
        parents = frozenset(rng.sample(candidate_pool, num_parents))

        event_type = rng.choice([
            "code_generated", "validation_passed",
            "write_file", "execute_command", "task_completed"
        ])
        poset.append(
            event_type,
            {"data": f"event_{i}", "result": rng.randint(0, 100)},
            parents=parents,
        )

        # Update frontier: add the new event
        frontier.append(event.id)
        # Keep frontier bounded — prevents all events from being valid parents
        max_frontier = max(5, int(10 * width_factor))
        if len(frontier) > max_frontier:
            frontier = frontier[-max_frontier:]

    return poset


# ---------------------------------------------------------------------------
# Perturbation Functions
# ---------------------------------------------------------------------------

def _copy_poset(
    original: Poset,
    mutate_target: str = None,
    mutate_fn: Callable = None,
    drop_id: str = None,
    drop_subtree_root: str = None,
) -> Poset:
    """Copy a poset, optionally mutating or dropping events.

    Builds an id_map (old ID → new event ID) so parent references
    always point to valid events in the new poset.

    Parameters
    ----------
    original : Poset
        The source poset to copy.
    mutate_target : str or None
        Event ID whose payload should be mutated.
    mutate_fn : callable or None
        Function that takes the old payload dict and returns a new one.
    drop_id : str or None
        Event ID to skip (for leaf deletion).
    drop_subtree_root : str or None
        Event ID whose entire transitive descendant subtree should be dropped.
    """
    # Compute the set of IDs to drop if doing a subtree deletion
    to_drop = set()
    if drop_id:
        to_drop.add(drop_id)
    if drop_subtree_root:
        to_drop.add(drop_subtree_root)
        queue = [drop_subtree_root]
        while queue:
            current = queue.pop(0)
            for child in original.children.get(current, set()):
                if child not in to_drop:
                    to_drop.add(child)
                    queue.append(child)

    new_poset = Poset()
    id_map = {}  # old ID → new event ID

    for eid, event in original.events.items():
        if eid in to_drop:
            continue

        # Remap parents to new IDs (skip parents that were dropped)
        new_parents = frozenset(
            id_map[p] for p in event.parents
            if p in id_map and p not in to_drop
        )

        # Mutate payload if this is the target
        payload = dict(event.payload)
        if mutate_fn and eid == mutate_target:
            payload = mutate_fn(payload)

        new_event = new_poset.append(
            event.event_type,
            payload,
            parents=new_parents,
        )
        id_map[eid] = new_event.id

    return new_poset


def perturb_payload(poset: Poset, rng: random.Random) -> Poset:
    """Mutate a random event's payload."""
    if not poset.events:
        return poset
    target = rng.choice(list(poset.events.keys()))
    return _copy_poset(
        poset,
        mutate_target=target,
        mutate_fn=lambda p: {**p, "data": p.get("data", "") + str(rng.randint(0, 9))},
    )


def perturb_drop_leaf(poset: Poset, rng: random.Random) -> Poset:
    """Remove a random leaf event (no children)."""
    if not poset.events:
        return poset
    all_parents = set()
    for event in poset.events.values():
        all_parents.update(event.parents)
    leaves = [eid for eid in poset.events if eid not in all_parents]
    if not leaves:
        return poset
    target = rng.choice(leaves)
    return _copy_poset(poset, drop_id=target)


def perturb_drop_subtree(poset: Poset, rng: random.Random) -> Poset:
    """Remove a random event and all its descendants."""
    if not poset.events:
        return poset
    root = rng.choice(list(poset.events.keys()))
    return _copy_poset(poset, drop_subtree_root=root)


def perturb_deep_subtree(poset: Poset, rng: random.Random) -> Poset:
    """Remove a deep subtree — picks a root event (guaranteed large dP)."""
    if not poset.events:
        return poset
    # Find root events (events with no parents)
    all_parents = set()
    for event in poset.events.values():
        all_parents.update(event.parents)
    roots = [eid for eid in poset.events if not poset.events[eid].parents]
    if not roots:
        roots = list(poset.events.keys())
    target = rng.choice(roots)
    return _copy_poset(poset, drop_subtree_root=target)


def perturb_duplicate(poset: Poset, rng: random.Random) -> Poset:
    """Duplicate a random subtree."""
    if not poset.events:
        return poset

    root = rng.choice(list(poset.events.keys()))

    # Find all descendants of the chosen root
    subtree_ids = {root}
    queue = [root]
    while queue:
        current = queue.pop(0)
        for child in poset.children.get(current, set()):
            if child not in subtree_ids:
                subtree_ids.add(child)
                queue.append(child)

    # Pass 1: Copy all events, building id_map
    new_poset = Poset()
    id_map = {}
    for eid, event in poset.events.items():
        new_parents = frozenset(id_map[p] for p in event.parents if p in id_map)
        new_event = new_poset.append(
            event.event_type, dict(event.payload), parents=new_parents
        )
        id_map[eid] = new_event.id

    # Pass 2: Duplicate the subtree events with new IDs
    subtree_id_map = {}
    for eid in subtree_ids:
        event = poset.events[eid]
        # Remap parents: if parent is in subtree, use the duplicate's ID
        new_parents = frozenset(
            subtree_id_map.get(p, id_map.get(p))
            for p in event.parents
            if p in id_map or p in subtree_id_map
        )
        dup_event = new_poset.append(
            event.event_type, dict(event.payload), parents=new_parents
        )
        subtree_id_map[eid] = dup_event.id

    return new_poset


PERTURBATIONS = {
    "payload": perturb_payload,
    "drop_leaf": perturb_drop_leaf,
    "drop_subtree": perturb_drop_subtree,
    "deep_subtree": perturb_deep_subtree,
    "duplicate": perturb_duplicate,
}


# ---------------------------------------------------------------------------
# Dataset Generator
# ---------------------------------------------------------------------------

def generate_dataset(
    num_posets: int = 5,
    seed: int = 42,
    output_path: str = "dataset.jsonl",
) -> List[Dict]:
    """Generate a controlled experimental dataset.

    Each base poset has different depth/width structure to measure
    whether dT responds to sequential depth or branching width.
    """
    rng = random.Random(seed)
    psi = PsiExecutor(seed=seed)
    records = []

    for i in range(min(num_posets, len(POSET_CONFIGS))):
        depth, width = POSET_CONFIGS[i]
        poset = generate_base_poset(
            f"P0_{i}", num_events=20, seed=seed + i,
            depth_factor=depth, width_factor=width,
        )

        for kappa in KAPPA_CLASSES:
            for r_target in R_SHELLS:
                attempts = 0
                accepted = 0
                max_attempts = SAMPLES_PER_SHELL * 5

                while accepted < SAMPLES_PER_SHELL and attempts < max_attempts:
                    attempts += 1

                    perturb_fn = PERTURBATIONS[kappa]
                    perturbed = perturb_fn(poset, rng)

                    dp = dP(poset, perturbed)

                    # Shell acceptance: 50% tolerance around target
                    if not (0.5 * r_target <= dp <= 1.5 * r_target):
                        continue

                    accepted += 1

                    # Replay both posets
                    trace0 = psi.replay(poset)
                    trace1 = psi.replay(perturbed)

                    # Verify determinism
                    trace0_replay = psi.replay(poset)
                    replay_det = trace0["hash"] == trace0_replay["hash"]

                    # Compute aligned trace distance
                    dt = dT_aligned(trace0["points"], trace1["points"])

                    records.append({
                        "record_id": str(uuid.uuid4()),
                        "P0_id": f"P0_{i}",
                        "depth_factor": depth,
                        "width_factor": width,
                        "kappa": kappa,
                        "r_target": r_target,
                        "dP": dp,
                        "dT_aligned": dt,
                        "replay_deterministic": replay_det,
                        "trace_meta": {
                            "len_T0": len(trace0["points"]),
                            "len_T1": len(trace1["points"]),
                        },
                    })

    if output_path:
        with open(output_path, "w") as f:
            for record in records:
                f.write(json.dumps(record) + "\n")

    return records


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Clean sweep — remove old dataset
    import os
    if os.path.exists("dataset.jsonl"):
        os.remove("dataset.jsonl")
        print("Removed old dataset.jsonl")

    records = generate_dataset(num_posets=5, output_path="dataset.jsonl")
    print(f"Generated {len(records)} records")
