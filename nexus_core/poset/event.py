"""The Event primitive — an immutable node in the causal poset."""

from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet
import uuid


@dataclass(frozen=True)
class Event:
    """An immutable event in the causal poset. The fundamental unit of computation."""
    
    event_type: str
    payload: Dict[str, Any] = field(default_factory=dict)
    parents: FrozenSet[str] = field(default_factory=frozenset)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def __hash__(self):
        return hash(self.id)
    
    def __eq__(self, other):
        return isinstance(other, Event) and self.id == other.id
