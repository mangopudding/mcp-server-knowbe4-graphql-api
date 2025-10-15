"""Topic resolution for query discovery.

This module provides the TopicResolver class that helps users discover
relevant queries when they make vague requests.
"""

from typing import Dict, List, Any, Optional
from .topic_definitions import TOPIC_MAP


class TopicResolver:
    """Resolves topics to relevant queries and provides clarifying questions.

    The resolver helps Claude understand what queries are available for
    a given topic and provides suggested questions to narrow down vague requests.
    """

    def __init__(self):
        """Initialize topic resolver with topic definitions."""
        self.topic_map = TOPIC_MAP

    def resolve(self, topic: str) -> Dict[str, Any]:
        """Resolve a topic to available queries and clarifying questions.

        Args:
            topic: Topic name (e.g., 'training', 'users', 'security').

        Returns:
            Dictionary with available queries and clarifying questions,
            or error/suggestion if topic not found.
        """
        # Normalize topic
        topic_lower = topic.lower().strip()

        # Find matching topic
        if topic_lower in self.topic_map:
            result = {
                "success": True,
                "topic": topic,
                "available_queries": self.topic_map[topic_lower]["queries"],
                "clarifying_questions": self.topic_map[topic_lower]["clarifying_questions"],
                "suggestion": "Ask the user one of the clarifying questions to narrow down their request",
                "usage_guide": {
                    "workflow": [
                        "1. Ask user a clarifying question to identify their specific need",
                        "2. Select the appropriate query from available_queries",
                        "3. If the query requires variables, get them first (see 'get_X_from' field)",
                        "4. Execute using: get_quick_query(query_name, variables={...})",
                        "5. Present results to user"
                    ],
                    "example_workflow": (
                        f"User asks about {topic} → discover_queries('{topic}') → "
                        f"Ask clarifying question → Execute appropriate query"
                    )
                }
            }

            # Add tip about parameterized queries
            has_params = any(q.get('requires') for q in self.topic_map[topic_lower]["queries"])
            if has_params:
                result["tip"] = (
                    "Some queries require variables (like campaignId or userId). "
                    "Check the 'requires' and 'get_X_from' fields for guidance "
                    "on getting these values first."
                )

            return result

        # Try fuzzy matching
        matches = self._fuzzy_match_topics(topic_lower)
        if matches:
            return {
                "success": True,
                "topic": topic,
                "matched_topics": matches,
                "suggestion": (
                    f"The topic '{topic}' might relate to: {', '.join(matches)}. "
                    f"Try discover_queries() with one of these topics."
                )
            }

        # No match - provide all available topics
        return {
            "success": False,
            "topic": topic,
            "error": f"Unknown topic: {topic}",
            "available_topics": self.list_all_topics(),
            "suggestion": f"Try one of the available topics: {', '.join(self.list_all_topics())}"
        }

    def _fuzzy_match_topics(self, topic: str) -> List[str]:
        """Find topics that might match the given topic string.

        Args:
            topic: Topic string to match.

        Returns:
            List of matching topic names.
        """
        matches = []
        for key in self.topic_map.keys():
            if topic in key or key in topic:
                matches.append(key)
        return matches

    def list_all_topics(self) -> List[str]:
        """List all available topics.

        Returns:
            List of topic names.
        """
        return list(self.topic_map.keys())

    def get_topic_info(self, topic: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific topic.

        Args:
            topic: Topic name.

        Returns:
            Topic information dictionary or None if not found.
        """
        topic_lower = topic.lower().strip()
        return self.topic_map.get(topic_lower)

    def search_queries_by_keyword(self, keyword: str) -> Dict[str, List[Dict[str, Any]]]:
        """Search for queries across all topics by keyword.

        Args:
            keyword: Keyword to search for in query names and descriptions.

        Returns:
            Dictionary mapping topics to matching queries.
        """
        keyword_lower = keyword.lower()
        results = {}

        for topic_name, topic_data in self.topic_map.items():
            matching_queries = []
            for query in topic_data["queries"]:
                # Search in name and description
                if (keyword_lower in query["name"].lower() or
                    keyword_lower in query["description"].lower()):
                    matching_queries.append(query)

            if matching_queries:
                results[topic_name] = matching_queries

        return results

    def get_all_queries_requiring_variables(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get all queries that require variables, organized by topic.

        Returns:
            Dictionary mapping topics to parameterized queries.
        """
        results = {}

        for topic_name, topic_data in self.topic_map.items():
            parameterized = [
                q for q in topic_data["queries"]
                if q.get("requires")
            ]
            if parameterized:
                results[topic_name] = parameterized

        return results
