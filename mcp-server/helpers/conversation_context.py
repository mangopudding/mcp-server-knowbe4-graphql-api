"""Conversation context tracking for multi-turn conversations.

Week 3 Refactoring:
- Extracted from main.py lines 42-154
- Tracks conversation state across multiple questions
- Manages entity cache (campaigns, users, groups) with TTL
"""

from typing import Dict, Any, Optional, List


class ConversationContext:
    """Track conversation state across multiple questions."""

    def __init__(self):
        """Initialize conversation context with empty state."""
        self.context: Dict[str, Any] = {}
        self.last_query_results: Dict[str, Dict[str, Any]] = {}
        self.entity_cache: Dict[str, Dict[str, Any]] = {}

    def extract_context(self, query_name: str, result: Dict[str, Any]) -> None:
        """Extract reusable IDs and entities from query results."""
        import time

        # Extract campaign IDs
        if "training" in query_name.lower() or "campaign" in query_name.lower():
            campaigns = result.get("data", {}).get("trainingCampaigns", {}).get("nodes", [])
            if campaigns:
                self.context["last_campaign_id"] = campaigns[0].get("id")
                self.context["last_campaign_name"] = campaigns[0].get("name")
                self.context["available_campaigns"] = {
                    c.get("name"): c.get("id") for c in campaigns
                }
                self.entity_cache["campaign"] = {
                    "id": campaigns[0].get("id"),
                    "name": campaigns[0].get("name"),
                    "timestamp": time.time()
                }

        # Extract user IDs
        if "user" in query_name.lower():
            users = result.get("data", {}).get("users", {}).get("nodes", [])
            if users:
                self.context["last_user_id"] = users[0].get("id")
                self.context["last_user_name"] = f"{users[0].get('firstName')} {users[0].get('lastName')}"
                self.context["available_users"] = {
                    f"{u.get('firstName')} {u.get('lastName')}": u.get("id")
                    for u in users
                }
                self.entity_cache["user"] = {
                    "id": users[0].get("id"),
                    "name": self.context["last_user_name"],
                    "timestamp": time.time()
                }

        # Extract group IDs
        if "group" in query_name.lower():
            groups = result.get("data", {}).get("groups", {}).get("nodes", [])
            if groups:
                self.context["last_group_id"] = groups[0].get("id")
                self.context["available_groups"] = {
                    g.get("name"): g.get("id") for g in groups
                }

        # Store full results with TTL (5 minutes)
        self.last_query_results[query_name] = {
            "data": result,
            "timestamp": time.time(),
            "ttl": 300
        }

    def get_variable(self, var_name: str, hint: Optional[str] = None) -> Optional[Any]:
        """Get variable from context with optional hint-based matching."""
        if var_name == "campaignId":
            # Try hint-based matching first
            if hint and "available_campaigns" in self.context:
                for name, id in self.context["available_campaigns"].items():
                    if hint.lower() in name.lower():
                        return id
            # Fall back to last used campaign
            return self.context.get("last_campaign_id")

        if var_name == "userId":
            if hint and "available_users" in self.context:
                for name, id in self.context["available_users"].items():
                    if hint.lower() in name.lower():
                        return id
            return self.context.get("last_user_id")

        if var_name == "groupId":
            if hint and "available_groups" in self.context:
                for name, id in self.context["available_groups"].items():
                    if hint.lower() in name.lower():
                        return id
            return self.context.get("last_group_id")

        return None

    def has_context_for(self, variables_needed: List[str]) -> bool:
        """Check if we have context for all needed variables."""
        return all(self.get_variable(var) is not None for var in variables_needed)

    def get_recent_entity(self, entity_type: str) -> Optional[Dict[str, Any]]:
        """Get recently mentioned entity (campaign, user, group)."""
        import time
        entity = self.entity_cache.get(entity_type)
        if entity and (time.time() - entity["timestamp"]) < 300:  # 5 min TTL
            return entity
        return None

    def clear_old_context(self):
        """Remove context older than TTL."""
        import time
        current_time = time.time()
        for query_name in list(self.last_query_results.keys()):
            result_data = self.last_query_results[query_name]
            if current_time - result_data["timestamp"] > result_data["ttl"]:
                del self.last_query_results[query_name]

        # Clear entity cache older than 5 minutes
        for entity_type in list(self.entity_cache.keys()):
            if current_time - self.entity_cache[entity_type]["timestamp"] > 300:
                del self.entity_cache[entity_type]
