"""The CausalPoset — append-only, deterministic, the single source of truth."""

import json
import os
from typing import Dict, Set, List, Optional, FrozenSet, Any
from collections import defaultdict

from nexus_core.poset.event import Event


class Poset:
    """Append-only causal poset. Events are added with explicit causal parents.
    
    The partial order ≺ is the transitive closure of the parent relation.
    This is the single primitive from which everything else derives.
    """
    
    def __init__(self, storage_path: Optional[str] = None):
        self.events: Dict[str, Event] = {}
        self.children: Dict[str, Set[str]] = defaultdict(set)
        self.storage_path = storage_path
        
        if storage_path and os.path.exists(storage_path):
            self._load()
    
    def append(self, event_type: str, payload: Dict[str, Any] = None,
               parents: FrozenSet[str] = frozenset()) -> Event:
        """Append a new event. All parents must already exist in the poset."""
        for p in parents:
            if p not in self.events:
                raise ValueError(f"Parent event '{p}' not found in poset")
        
        event = Event(
            event_type=event_type,
            payload=payload or {},
            parents=parents,
        )
        
        self.events[event.id] = event
        for p in parents:
            self.children[p].add(event.id)
        
        if self.storage_path:
            self._save(event)
        
        return event
    
    def is_ancestor(self, ancestor_id: str, descendant_id: str) -> bool:
        """Check if ancestor ≺ descendant in the partial order."""
        if ancestor_id == descendant_id:
            return True
        if ancestor_id not in self.events:
            return False
        
        visited = set()
        queue = [ancestor_id]
        while queue:
            current = queue.pop(0)
            for child in self.children.get(current, set()):
                if child == descendant_id:
                    return True
                if child not in visited:
                    visited.add(child)
                    queue.append(child)
        return False
    
    def is_comparable(self, e1: str, e2: str) -> bool:
        """Check if two events are causally related."""
        return self.is_ancestor(e1, e2) or self.is_ancestor(e2, e1)
    
    def downward_closure(self, event_ids: Set[str]) -> Set[str]:
        """Return the smallest ideal containing the given events."""
        result = set()
        queue = list(event_ids)
        while queue:
            eid = queue.pop(0)
            if eid in result or eid not in self.events:
                continue
            result.add(eid)
            for p in self.events[eid].parents:
                if p not in result:
                    queue.append(p)
        return result
    
    def is_ideal(self, event_ids: Set[str]) -> bool:
        """Check if a set of events is downward-closed (an ideal)."""
        for eid in event_ids:
            event = self.events.get(eid)
            if event:
                for p in event.parents:
                    if p not in event_ids:
                        return False
        return True
    
    def topological_sort(self, event_ids: Set[str]) -> List[str]:
        """Return a deterministic linear extension of the subposet."""
        in_degree = {e: 0 for e in event_ids}
        children_in_set = {e: set() for e in event_ids}
        
        for e in event_ids:
            for child in self.children.get(e, set()):
                if child in event_ids:
                    children_in_set[e].add(child)
                    in_degree[child] = in_degree.get(child, 0) + 1
        
        queue = sorted([e for e in event_ids if in_degree[e] == 0])
        result = []
        while queue:
            current = queue.pop(0)
            result.append(current)
            for child in children_in_set.get(current, set()):
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)
            queue.sort()
        
        return result
    
    def _save(self, event: Event):
        """Persist an event to the append-only log."""
        with open(self.storage_path, "a") as f:
            f.write(json.dumps({
                "id": event.id,
                "event_type": event.event_type,
                "parents": list(event.parents),
                "payload": event.payload,
            }) + "\n")
            f.flush()
            os.fsync(f.fileno())
    
    def _load(self):
        """Load events from the append-only log."""
        with open(self.storage_path, "r") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    event = Event(
                        id=data["id"],
                        event_type=data["event_type"],
                        parents=frozenset(data["parents"]),
                        payload=data["payload"],
                    )
                    self.events[event.id] = event
                    for p in event.parents:
                        self.children[p].add(event.id)
                except (json.JSONDecodeError, KeyError):
                    continue
