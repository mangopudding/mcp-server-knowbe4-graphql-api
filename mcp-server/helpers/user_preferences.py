"""User preference tracking and learning.

Week 3 Refactoring:
- Extracted from main.py lines 156-232
- Tracks and learns user preferences over time (Phase 4.2)
- Detects routine query patterns and frequent entities
"""

from typing import Dict, Any, Optional, List


class UserPreferences:
    """Track and learn user preferences over time (Phase 4.2)."""

    def __init__(self, user_id: str = "default"):
        """Initialize user preferences with empty state."""
        self.user_id = user_id
        self.preferences: Dict[str, Any] = {}
        self.query_history: List[Dict[str, Any]] = []
        self.frequent_entities: Dict[str, Dict[Any, int]] = {}

    def record_query(self, query_name: str, variables: Dict[str, Any], format_requested: str) -> None:
        """Record a query for pattern analysis."""
        import time
        self.query_history.append({
            "query": query_name,
            "variables": variables,
            "format": format_requested,
            "timestamp": time.time()
        })

        # Keep last 100 queries
        if len(self.query_history) > 100:
            self.query_history.pop(0)

        # Update frequent entities
        for var_name, var_value in variables.items():
            if var_name not in self.frequent_entities:
                self.frequent_entities[var_name] = {}
            if var_value not in self.frequent_entities[var_name]:
                self.frequent_entities[var_name][var_value] = 0
            self.frequent_entities[var_name][var_value] += 1

    def get_preferred_format(self) -> str:
        """Determine user's preferred response format."""
        format_counts: Dict[str, int] = {}
        for query in self.query_history[-20:]:  # Last 20 queries
            fmt = query["format"]
            format_counts[fmt] = format_counts.get(fmt, 0) + 1

        if format_counts:
            return max(format_counts, key=lambda x: format_counts[x])
        return "summary"

    def get_frequent_entities(self, entity_type: str, limit: int = 5) -> List[Any]:
        """Get most frequently used entities."""
        entities = self.frequent_entities.get(entity_type, {})
        sorted_entities = sorted(entities.items(), key=lambda x: x[1], reverse=True)
        return [entity for entity, count in sorted_entities[:limit]]

    def detect_routine_pattern(self) -> Optional[str]:
        """Detect if user has a routine query pattern."""
        from datetime import datetime

        # Check for Monday morning pattern
        monday_morning_queries = [
            q for q in self.query_history
            if datetime.fromtimestamp(q["timestamp"]).weekday() == 0  # Monday
            and 6 <= datetime.fromtimestamp(q["timestamp"]).hour <= 10  # Morning
        ]

        if len(monday_morning_queries) >= 3:
            # User has a Monday morning routine
            query_list = [q["query"] for q in monday_morning_queries]
            most_common = max(set(query_list), key=query_list.count)
            return f"monday_morning:{most_common}"

        return None

    def get_preference_summary(self) -> Dict[str, Any]:
        """Get summary of learned preferences."""
        return {
            "total_queries": len(self.query_history),
            "preferred_format": self.get_preferred_format(),
            "frequent_campaigns": self.get_frequent_entities("campaignId", 3),
            "frequent_users": self.get_frequent_entities("userId", 3),
            "routine_pattern": self.detect_routine_pattern()
        }
