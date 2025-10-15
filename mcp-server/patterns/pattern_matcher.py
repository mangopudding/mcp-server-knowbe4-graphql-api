"""Pattern matching engine for query suggestions.

This module provides the PatternMatcher class that uses regex patterns
to match user questions to appropriate pre-optimized queries.
"""

import re
from typing import Dict, List, Any, Optional
from .pattern_definitions import (
    TRAINING_PATTERNS,
    USER_PATTERNS,
    PHISHING_PATTERNS,
    SECURITY_PATTERNS,
    ACCOUNT_PATTERNS,
    GROUP_PATTERNS,
    AUDIT_PATTERNS,
    ENROLLMENT_PATTERNS,
    TOPIC_KEYWORDS
)


class PatternMatcher:
    """Matches user questions to appropriate queries using regex patterns.

    The matcher uses a priority-ordered list of patterns to find the best
    matching query for a user's natural language question.
    """

    def __init__(self):
        """Initialize pattern matcher with all pattern definitions."""
        self.patterns = self._load_all_patterns()
        self.topic_keywords = TOPIC_KEYWORDS

    def _load_all_patterns(self) -> List[Dict[str, Any]]:
        """Combine all pattern lists in priority order.

        Returns:
            List of all pattern configurations.
        """
        return (
            TRAINING_PATTERNS +
            USER_PATTERNS +
            PHISHING_PATTERNS +
            SECURITY_PATTERNS +
            ACCOUNT_PATTERNS +
            GROUP_PATTERNS +
            AUDIT_PATTERNS +
            ENROLLMENT_PATTERNS
        )

    def suggest_query(self, user_question: str) -> Dict[str, Any]:
        """Find best matching query for a user question.

        Args:
            user_question: The user's natural language question.

        Returns:
            Dictionary with suggested query and metadata, or fallback suggestion.
        """
        question_lower = user_question.lower()

        # Try to match patterns
        for pattern_config in self.patterns:
            if re.search(pattern_config["pattern"], question_lower):
                result = {
                    "success": True,
                    "user_question": user_question,
                    "suggested_query": pattern_config["query"],
                    "confidence": pattern_config["confidence"],
                    "reasoning": pattern_config["reasoning"],
                    "variables_needed": pattern_config.get("variables", []),
                    "fallback_queries": pattern_config.get("fallback", [])
                }

                # Add variable guidance if needed
                if pattern_config.get("variables"):
                    result["get_variables_from"] = pattern_config.get("get_variables_from", {})

                # Add workflow if provided
                if pattern_config.get("workflow"):
                    result["workflow"] = pattern_config["workflow"]

                # Add usage example
                if result["variables_needed"]:
                    result["example"] = f"get_quick_query('{pattern_config['query']}', variables={{...}})"
                else:
                    result["example"] = f"get_quick_query('{pattern_config['query']}')"

                return result

        # No pattern matched - return fallback suggestion
        return self._generate_fallback_suggestion(user_question, question_lower)

    def _generate_fallback_suggestion(
        self,
        user_question: str,
        question_lower: str
    ) -> Dict[str, Any]:
        """Generate fallback suggestion when no pattern matches.

        Args:
            user_question: Original user question.
            question_lower: Lowercased question for keyword matching.

        Returns:
            Fallback suggestion with possible topics.
        """
        # Try to identify topic from keywords
        suggested_topics = []
        for topic, keywords in self.topic_keywords.items():
            if any(keyword in question_lower for keyword in keywords):
                suggested_topics.append(topic)

        return {
            "success": False,
            "user_question": user_question,
            "suggested_query": None,
            "confidence": "low",
            "reasoning": "No specific pattern matched - question may be too vague",
            "suggestion": (
                f"Use discover_queries(topic='{suggested_topics[0]}') to explore available queries"
                if suggested_topics
                else "Use discover_queries() with a relevant topic"
            ),
            "possible_topics": suggested_topics if suggested_topics else list(self.topic_keywords.keys()),
            "tip": "Try rephrasing the question to be more specific, or use discover_queries() to see available options"
        }

    def get_patterns_for_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all patterns for a specific category.

        Args:
            category: Category name (e.g., 'training', 'users', 'phishing').

        Returns:
            List of pattern configurations for that category.
        """
        category_map = {
            "training": TRAINING_PATTERNS,
            "users": USER_PATTERNS,
            "phishing": PHISHING_PATTERNS,
            "security": SECURITY_PATTERNS,
            "account": ACCOUNT_PATTERNS,
            "groups": GROUP_PATTERNS,
            "audit": AUDIT_PATTERNS,
            "enrollments": ENROLLMENT_PATTERNS
        }

        return category_map.get(category.lower(), [])

    def list_all_categories(self) -> List[str]:
        """List all available pattern categories.

        Returns:
            List of category names.
        """
        return [
            "training",
            "users",
            "phishing",
            "security",
            "account",
            "groups",
            "audit",
            "enrollments"
        ]
