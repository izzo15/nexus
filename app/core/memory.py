"""Memory management module with Redis backend for conversation history."""

import logging
import json
import time
from typing import Dict, List, Optional, Any
from datetime import datetime

from app.core.config import settings

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

logger = logging.getLogger(__name__)


class MemoryManager:
    """Manages conversation memory and context using Redis."""

    def __init__(self):
        if not REDIS_AVAILABLE:
            raise ImportError("Redis package not installed. Install with: pip install redis")
        
        self.redis_client = redis.Redis(
            host=settings.redis_url.replace("redis://", "").split(":")[0],
            port=int(settings.redis_url.split(":")[-1].split("/")[0]),
            decode_responses=True,
            protocol=2,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True,
        )
        self.prefix = settings.redis_memory_prefix
        self._test_connection()

    def _test_connection(self):
        """Test Redis connection."""
        try:
            self.redis_client.ping()
            logger.info("Redis connection established")
        except redis.ConnectionError:
            logger.warning("Redis connection failed - memory features disabled")
            raise

    def _get_conversation_key(self, conversation_id: str) -> str:
        return f"{self.prefix}conversation:{conversation_id}"

    def _get_user_key(self, user_id: str) -> str:
        return f"{self.prefix}user:{user_id}"

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        try:
            key = self._get_conversation_key(conversation_id)
            message = {
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat(),
                "metadata": metadata or {},
            }
            self.redis_client.lpush(key, json.dumps(message))
            self.redis_client.expire(key, settings.redis_conversation_ttl)
            return True
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to add message: {e}")
            return False

    def get_history(
        self,
        conversation_id: str,
        limit: int = 50,
    ) -> List[Dict[str, str]]:
        try:
            key = self._get_conversation_key(conversation_id)
            messages = self.redis_client.lrange(key, 0, limit - 1)
            result = []
            for msg in messages:
                data = json.loads(msg)
                result.append({
                    "role": data["role"],
                    "content": data["content"],
                })
            return result
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to get history: {e}")
            return []

    def clear_conversation(self, conversation_id: str) -> bool:
        try:
            key = self._get_conversation_key(conversation_id)
            self.redis_client.delete(key)
            return True
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to clear conversation: {e}")
            return False

    def store_user_preference(
        self,
        user_id: str,
        key: str,
        value: Any,
    ) -> bool:
        try:
            user_key = self._get_user_key(user_id)
            prefs = self.redis_client.get(user_key)
            if prefs:
                all_prefs = json.loads(prefs)
            else:
                all_prefs = {}
            all_prefs[key] = value
            self.redis_client.setex(
                user_key,
                settings.redis_user_preferences_ttl,
                json.dumps(all_prefs),
            )
            return True
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to store preference: {e}")
            return False

    def get_user_preference(
        self,
        user_id: str,
        key: str,
        default: Any = None,
    ) -> Any:
        try:
            user_key = self._get_user_key(user_id)
            prefs = self.redis_client.get(user_key)
            if prefs:
                all_prefs = json.loads(prefs)
                return all_prefs.get(key, default)
            return default
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to get preference: {e}")
            return default

    # Aliases for backward compatibility with workers
    def get_conversation_history(self, conversation_id: str, limit: int = 50, offset: int = 0) -> List[Dict[str, str]]:
        """Alias for get_history with offset support."""
        try:
            key = self._get_conversation_key(conversation_id)
            end = offset + limit - 1
            start = offset
            messages = self.redis_client.lrange(key, start, end)
            result = []
            for msg in messages:
                data = json.loads(msg)
                result.append({"role": data["role"], "content": data["content"]})
            return result
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to get conversation history: {e}")
            return []

    def get_recent_conversation_context(self, conversation_id: str, max_messages: int = 10) -> List[Dict[str, str]]:
        """Get recent messages as context for LLM."""
        return self.get_history(conversation_id, max_messages)

    def set_user_preference(self, user_id: str, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """Alias for store_user_preference."""
        return self.store_user_preference(user_id, key, value)

    def get_all_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get all preferences for a user."""
        try:
            user_key = self._get_user_key(user_id)
            prefs = self.redis_client.get(user_key)
            if prefs:
                return json.loads(prefs)
            return {}
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to get all preferences: {e}")
            return {}

    def set_context(self, context_id: str, data: Any, expire: Optional[int] = None) -> bool:
        """Store a context object by ID."""
        try:
            key = f"{self.prefix}context:{context_id}"
            self.redis_client.setex(
                key,
                expire or settings.redis_conversation_ttl,
                json.dumps(data),
            )
            return True
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to set context: {e}")
            return False

    def get_context(self, context_id: str) -> Optional[Any]:
        """Get a context object by ID."""
        try:
            key = f"{self.prefix}context:{context_id}"
            data = self.redis_client.get(key)
            if data:
                return json.loads(data)
            return None
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to get context: {e}")
            return None

    def search_conversations(self, query: str, user_id: str = "default", limit: int = 10) -> List[Dict[str, Any]]:
        """Search conversations by content (basic scan of recent keys)."""
        try:
            # Basic implementation: scan conversation keys and filter by content
            pattern = f"{self.prefix}conversation:*"
            results = []
            for key in self.redis_client.scan_iter(match=pattern, count=100):
                messages = self.redis_client.lrange(key, 0, 20)
                for msg in messages:
                    data = json.loads(msg)
                    if query.lower() in data.get("content", "").lower():
                        results.append({
                            "key": key,
                            "role": data["role"],
                            "content": data["content"],
                            "timestamp": data.get("timestamp", ""),
                        })
                        break
                if len(results) >= limit:
                    break
            return results[:limit]
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to search conversations: {e}")
            return []


# Singleton instance
_memory_manager = None


def get_memory_manager() -> "MemoryManager":
    """Get or create the memory manager singleton.
    
    Returns:
        MemoryManager instance or None if Redis is unavailable
    """
    global _memory_manager
    if _memory_manager is None:
        try:
            _memory_manager = MemoryManager()
            logger.info("Memory manager initialized successfully")
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.warning(f"Redis not available, memory features disabled: {e}")
            return None
    return _memory_manager


def add_message_to_conversation(conversation_id, role, content, metadata=None):
    mgr = get_memory_manager()
    return mgr.add_message(conversation_id, role, content, metadata) if mgr else False

def get_conversation_history(conversation_id, limit=50, offset=0):
    mgr = get_memory_manager()
    return mgr.get_conversation_history(conversation_id, limit, offset) if mgr else []

def get_conversation_context(conversation_id, max_messages=10):
    mgr = get_memory_manager()
    return mgr.get_recent_conversation_context(conversation_id, max_messages) if mgr else []

def set_user_preference(user_id, key, value, expire=None):
    mgr = get_memory_manager()
    return mgr.set_user_preference(user_id, key, value, expire) if mgr else False

def get_user_preference(user_id, key, default=None):
    mgr = get_memory_manager()
    return mgr.get_user_preference(user_id, key, default) if mgr else default

def set_context(context_id, data, expire=None):
    mgr = get_memory_manager()
    return mgr.set_context(context_id, data, expire) if mgr else False

def get_context(context_id):
    mgr = get_memory_manager()
    return mgr.get_context(context_id) if mgr else None

def clear_conversation(conversation_id):
    mgr = get_memory_manager()
    return mgr.clear_conversation(conversation_id) if mgr else False
