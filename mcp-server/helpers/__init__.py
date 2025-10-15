"""Helper classes and utilities for the MCP server.

Week 3 Refactoring:
- Extracts ~580 lines of helper logic from main.py
- Provides conversation context tracking, user preferences, NLP extraction, and dashboard detection
"""

from .conversation_context import ConversationContext
from .user_preferences import UserPreferences
from .nlp_helpers import (
    search_campaigns_by_name,
    search_users_by_name,
    extract_variables_from_question
)
from .dashboard_helpers import (
    FOLLOW_UP_SUGGESTIONS,
    generate_follow_up_suggestions,
    detect_and_execute_dashboard
)

__all__ = [
    "ConversationContext",
    "UserPreferences",
    "search_campaigns_by_name",
    "search_users_by_name",
    "extract_variables_from_question",
    "FOLLOW_UP_SUGGESTIONS",
    "generate_follow_up_suggestions",
    "detect_and_execute_dashboard"
]
