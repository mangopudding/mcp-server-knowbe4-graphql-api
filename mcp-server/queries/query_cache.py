"""Query cache for KnowBe4 GraphQL MCP Server.

Simple in-memory cache with TTL support.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta


class QueryCache:
    """Simple in-memory cache for query results.

    Improves response time for frequently accessed data.
    """

    def __init__(self, default_ttl: int = 300):
        """Initialize cache.

        Args:
            default_ttl: Default time-to-live in seconds (default: 5 minutes).
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl

    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired.

        Args:
            key: Cache key.

        Returns:
            Cached value or None if expired/not found.
        """
        if key not in self.cache:
            return None

        entry = self.cache[key]
        now = datetime.now()

        # Double-check TTL verification (SECURITY FIX: L4)
        # Check both expires_at and created_at + default_ttl to catch:
        # - Clock skew
        # - TTL changes after cache creation
        # - Memory corruption
        if now > entry["expires_at"]:
            del self.cache[key]
            return None

        # Additional verification: check if entry has exceeded default TTL
        # This catches cases where expires_at might be tampered with
        time_since_creation = (now - entry["created_at"]).total_seconds()
        if time_since_creation > self.default_ttl:
            del self.cache[key]
            return None

        return entry["value"]

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set cache value with TTL.

        Args:
            key: Cache key.
            value: Value to cache.
            ttl: Time-to-live in seconds (uses default if not specified).
        """
        ttl = ttl or self.default_ttl
        self.cache[key] = {
            "value": value,
            "expires_at": datetime.now() + timedelta(seconds=ttl),
            "created_at": datetime.now()
        }

    def clear(self) -> None:
        """Clear all cached entries."""
        self.cache.clear()

    def remove(self, key: str) -> bool:
        """Remove specific cache entry.

        Args:
            key: Cache key.

        Returns:
            True if removed, False if not found.
        """
        if key in self.cache:
            del self.cache[key]
            return True
        return False

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.

        Returns:
            Dictionary with cache stats.
        """
        now = datetime.now()
        active_entries = sum(1 for entry in self.cache.values() if now <= entry["expires_at"])

        return {
            "total_entries": len(self.cache),
            "active_entries": active_entries,
            "expired_entries": len(self.cache) - active_entries
        }