"""Event system for Nexus - publish-subscribe event bus."""

import asyncio
import uuid
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Callable, Optional


@dataclass
class Event:
    """An event in the Nexus event bus."""
    type: str
    data: Dict[str, Any]
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    trace_id: Optional[str] = None


class EventBus:
    """
    Lightweight publish-subscribe event bus using asyncio.Queue.
    Supports wildcard subscriptions ('*') and snapshot-safe iteration.
    """
    
    def __init__(self):
        self._queue = asyncio.Queue()
        self._subscribers: Dict[str, List[Callable]] = {}
    
    def subscribe(self, event_type: str, callback: Callable):
        """Subscribe to a specific event type or '*' for all events."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
    
    async def publish(self, event: Event):
        """Publish an event to all matching subscribers."""
        await self._queue.put(event)
        
        # Snapshot subscribers to prevent mutation during iteration
        callbacks = list(
            self._subscribers.get(event.type, []) +
            self._subscribers.get("*", [])
        )
        
        for callback in callbacks:
            try:
                await callback(event)
            except (ValueError, ConnectionError, TimeoutError) as e:
                print(f"[EventBus] Error in subscriber callback: {e}")


# Global singleton
bus = EventBus()
