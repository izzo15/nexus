"""
Persistent knowledge store for Nexus.

Remembers:
- Patches already applied (prevents duplicate work)
- Research findings (innovation crew discoveries)
- Quality score history (tracks improvement over time)
- Lessons learned (what worked and what didn't)

Uses Redis via the existing memory manager.
All operations return safe defaults if Redis is unreachable.
"""

import json
from typing import Any, Dict, List, Optional
from datetime import datetime

from app.core.memory import get_memory_manager


class KnowledgeStore:
    """Persistent memory for Nexus across autonomous cycles."""

    def __init__(self):
        manager = get_memory_manager()
        self.redis = manager.redis_client if manager else None

    # ------------------------------------------------------------------
    # Patch Tracking
    # ------------------------------------------------------------------

    def mark_patch_applied(self, finding_id: str, file_path: str) -> bool:
        """Record a patch that was applied so future cycles skip it."""
        if not self.redis:
            return False
        key = "nexus:knowledge:applied_patches"
        entry = json.dumps({
            "finding_id": finding_id,
            "file": file_path,
            "applied_at": datetime.now().isoformat(),
        })
        self.redis.sadd(key, entry)
        self.redis.expire(key, 86400 * 30)  # 30-day TTL
        return True

    def is_patch_applied(self, finding_id: str) -> bool:
        """Check if a patch with this finding_id was already applied."""
        if not self.redis:
            return False
        key = "nexus:knowledge:applied_patches"
        for entry in self.redis.smembers(key):
            try:
                data = json.loads(entry)
                if data.get("finding_id") == finding_id:
                    return True
            except json.JSONDecodeError:
                continue
        return False

    def get_applied_patches(self, limit: int = 50) -> List[Dict]:
        """Return recently applied patches."""
        if not self.redis:
            return []
        key = "nexus:knowledge:applied_patches"
        results = []
        for entry in self.redis.smembers(key):
            try:
                results.append(json.loads(entry))
            except json.JSONDecodeError:
                continue
        # Sort newest first, then limit
        results.sort(key=lambda x: x.get("applied_at", ""), reverse=True)
        return results[:limit]

    # ------------------------------------------------------------------
    # Research & Innovation
    # ------------------------------------------------------------------

    def store_research_finding(
        self, topic: str, summary: str, source_urls: Optional[List[str]] = None
    ):
        """Store a research finding for future reference."""
        if not self.redis:
            return
        key = "nexus:knowledge:research"
        entry = json.dumps({
            "topic": topic,
            "summary": summary[:500],
            "source_urls": source_urls or [],
            "discovered_at": datetime.now().isoformat(),
        })
        self.redis.lpush(key, entry)
        self.redis.ltrim(key, 0, 99)  # keep last 100

    def get_recent_research(self, limit: int = 10) -> List[Dict]:
        """Get most recent research findings."""
        if not self.redis:
            return []
        key = "nexus:knowledge:research"
        results = []
        items = self.redis.lrange(key, 0, limit - 1)
        for item in items:
            try:
                results.append(json.loads(item))
            except json.JSONDecodeError:
                continue
        return results

    def search_research(self, query: str, limit: int = 5) -> List[Dict]:
        """Search stored research for a topic."""
        if not self.redis:
            return []
        key = "nexus:knowledge:research"
        results = []
        items = self.redis.lrange(key, 0, -1)
        for item in items:
            try:
                data = json.loads(item)
                if (query.lower() in data.get("topic", "").lower() or
                    query.lower() in data.get("summary", "").lower()):
                    results.append(data)
            except json.JSONDecodeError:
                continue
        return results[:limit]

    # ------------------------------------------------------------------
    # Quality History
    # ------------------------------------------------------------------

    def record_quality(self, score: float, findings_count: int):
        """Record a quality score snapshot."""
        if not self.redis:
            return
        key = "nexus:knowledge:quality_history"
        entry = json.dumps({
            "score": round(score, 1),
            "findings": findings_count,
            "timestamp": datetime.now().isoformat(),
        })
        self.redis.lpush(key, entry)
        self.redis.ltrim(key, 0, 99)

    def get_quality_history(self, limit: int = 20) -> List[Dict]:
        """Get recent quality scores."""
        if not self.redis:
            return []
        key = "nexus:knowledge:quality_history"
        results = []
        items = self.redis.lrange(key, 0, limit - 1)
        for item in items:
            try:
                results.append(json.loads(item))
            except json.JSONDecodeError:
                continue
        return results

    # ------------------------------------------------------------------
    # Lessons Learned
    # ------------------------------------------------------------------

    def store_lesson(self, category: str, summary: str, success: bool):
        """Store a lesson (what worked or didn't)."""
        if not self.redis:
            return
        key = "nexus:knowledge:lessons"
        entry = json.dumps({
            "category": category,
            "summary": summary[:300],
            "success": success,
            "timestamp": datetime.now().isoformat(),
        })
        self.redis.lpush(key, entry)
        self.redis.ltrim(key, 0, 199)

    def get_lessons(self, limit: int = 20, success_only: bool = False) -> List[Dict]:
        """Get recent lessons, optionally filtered by success."""
        if not self.redis:
            return []
        key = "nexus:knowledge:lessons"
        results = []
        items = self.redis.lrange(key, 0, limit - 1)
        for item in items:
            try:
                data = json.loads(item)
                if success_only and not data.get("success", False):
                    continue
                results.append(data)
            except json.JSONDecodeError:
                continue
        return results


# Singleton instance – import this everywhere
knowledge = KnowledgeStore()