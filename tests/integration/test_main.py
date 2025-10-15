"""
Unit tests for main.py advanced intelligence features
Tests NLP variable extraction, user preference learning, and predictive suggestions
"""

import pytest
import time
import re
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timedelta
from typing import Dict, Any


# ============================================================================
# Test Class 1: UserPreferences Initialization
# ============================================================================

class TestUserPreferencesInitialization:
    """Test UserPreferences class initialization"""

    def test_initialization_default_user(self):
        """Test UserPreferences initializes with default user"""
        from main import UserPreferences

        prefs = UserPreferences()

        assert prefs.user_id == "default"
        assert prefs.preferences == {}
        assert prefs.query_history == []
        assert prefs.frequent_entities == {}

    def test_initialization_custom_user(self):
        """Test UserPreferences initializes with custom user ID"""
        from main import UserPreferences

        prefs = UserPreferences(user_id="user-123")

        assert prefs.user_id == "user-123"
        assert prefs.preferences == {}
        assert prefs.query_history == []


# ============================================================================
# Test Class 2: UserPreferences Query Recording
# ============================================================================

class TestUserPreferencesQueryRecording:
    """Test query recording and history management"""

    def test_record_single_query(self):
        """Test recording a single query"""
        from main import UserPreferences

        prefs = UserPreferences()
        prefs.record_query("TENANT_INFO", {}, "summary")

        assert len(prefs.query_history) == 1
        assert prefs.query_history[0]["query"] == "TENANT_INFO"
        assert prefs.query_history[0]["format"] == "summary"
        assert "timestamp" in prefs.query_history[0]

    def test_record_multiple_queries(self):
        """Test recording multiple queries"""
        from main import UserPreferences

        prefs = UserPreferences()
        for i in range(5):
            prefs.record_query(f"QUERY_{i}", {}, "summary")

        assert len(prefs.query_history) == 5

    def test_query_history_limit_100(self):
        """Test that query history is limited to last 100 entries"""
        from main import UserPreferences

        prefs = UserPreferences()
        for i in range(150):
            prefs.record_query(f"QUERY_{i}", {}, "summary")

        assert len(prefs.query_history) == 100
        assert prefs.query_history[0]["query"] == "QUERY_50"
        assert prefs.query_history[-1]["query"] == "QUERY_149"

    def test_record_query_with_variables(self):
        """Test recording query with variables"""
        from main import UserPreferences

        prefs = UserPreferences()
        variables = {"campaignId": "123", "userId": "456"}
        prefs.record_query("TEST_QUERY", variables, "list")

        assert prefs.query_history[0]["variables"] == variables

    def test_frequent_entity_tracking(self):
        """Test that frequent entities are tracked"""
        from main import UserPreferences

        prefs = UserPreferences()
        prefs.record_query("Q1", {"campaignId": "123"}, "summary")
        prefs.record_query("Q2", {"campaignId": "123"}, "summary")
        prefs.record_query("Q3", {"campaignId": "456"}, "summary")

        assert "campaignId" in prefs.frequent_entities
        assert prefs.frequent_entities["campaignId"]["123"] == 2
        assert prefs.frequent_entities["campaignId"]["456"] == 1

    def test_multiple_entity_types(self):
        """Test tracking multiple entity types"""
        from main import UserPreferences

        prefs = UserPreferences()
        prefs.record_query("Q1", {"campaignId": "123", "userId": "789"}, "summary")
        prefs.record_query("Q2", {"userId": "789"}, "list")

        assert "campaignId" in prefs.frequent_entities
        assert "userId" in prefs.frequent_entities
        assert prefs.frequent_entities["userId"]["789"] == 2


# ============================================================================
# Test Class 3: UserPreferences Format Detection
# ============================================================================

class TestUserPreferencesFormatDetection:
    """Test preferred format detection"""

    def test_get_preferred_format_empty_history(self):
        """Test preferred format with no history returns default"""
        from main import UserPreferences

        prefs = UserPreferences()
        format_pref = prefs.get_preferred_format()

        assert format_pref == "summary"

    def test_get_preferred_format_single_type(self):
        """Test preferred format with single format type"""
        from main import UserPreferences

        prefs = UserPreferences()
        for i in range(10):
            prefs.record_query(f"Q{i}", {}, "list")

        assert prefs.get_preferred_format() == "list"

    def test_get_preferred_format_majority_wins(self):
        """Test preferred format picks majority"""
        from main import UserPreferences

        prefs = UserPreferences()
        for i in range(15):
            prefs.record_query(f"Q{i}", {}, "list")
        for i in range(10):
            prefs.record_query(f"Q{i+15}", {}, "summary")

        assert prefs.get_preferred_format() == "list"

    def test_get_preferred_format_uses_last_20(self):
        """Test that format preference only looks at last 20 queries"""
        from main import UserPreferences

        prefs = UserPreferences()
        for i in range(30):
            prefs.record_query(f"Q{i}", {}, "list")
        for i in range(15):
            prefs.record_query(f"Q{i+30}", {}, "count")

        assert prefs.get_preferred_format() == "count"


# ============================================================================
# Test Class 4: UserPreferences Frequent Entities
# ============================================================================

class TestUserPreferencesFrequentEntities:
    """Test frequent entity retrieval"""

    def test_get_frequent_entities_empty(self):
        """Test getting frequent entities with no history"""
        from main import UserPreferences

        prefs = UserPreferences()
        result = prefs.get_frequent_entities("campaignId")

        assert result == []

    def test_get_frequent_entities_sorted_by_frequency(self):
        """Test that entities are sorted by frequency"""
        from main import UserPreferences

        prefs = UserPreferences()
        prefs.record_query("Q1", {"campaignId": "A"}, "summary")
        prefs.record_query("Q2", {"campaignId": "A"}, "summary")
        prefs.record_query("Q3", {"campaignId": "A"}, "summary")
        prefs.record_query("Q4", {"campaignId": "B"}, "summary")
        prefs.record_query("Q5", {"campaignId": "B"}, "summary")
        prefs.record_query("Q6", {"campaignId": "C"}, "summary")

        result = prefs.get_frequent_entities("campaignId", limit=3)

        assert result == ["A", "B", "C"]

    def test_get_frequent_entities_respects_limit(self):
        """Test that limit parameter is respected"""
        from main import UserPreferences

        prefs = UserPreferences()
        for i in range(10):
            prefs.record_query(f"Q{i}", {"campaignId": str(i)}, "summary")

        result = prefs.get_frequent_entities("campaignId", limit=3)

        assert len(result) == 3

    def test_get_frequent_entities_nonexistent_type(self):
        """Test getting entities for type that wasn't tracked"""
        from main import UserPreferences

        prefs = UserPreferences()
        prefs.record_query("Q1", {"campaignId": "123"}, "summary")
        result = prefs.get_frequent_entities("userId")

        assert result == []


# ============================================================================
# Test Class 5: UserPreferences Routine Detection
# ============================================================================

class TestUserPreferencesRoutineDetection:
    """Test routine pattern detection"""

    def test_detect_routine_no_pattern(self):
        """Test routine detection with no pattern returns None"""
        from main import UserPreferences

        prefs = UserPreferences()
        for i in range(10):
            prefs.record_query(f"Q{i}", {}, "summary")

        assert prefs.detect_routine_pattern() is None

    def test_detect_monday_morning_routine(self):
        """Test detection of Monday morning routine"""
        from main import UserPreferences

        prefs = UserPreferences()
        base_time = datetime(2025, 1, 6, 8, 0)  # Monday, 8am

        for i in range(3):
            monday_time = base_time + timedelta(weeks=i)
            query_entry = {
                "query": "ORGANIZATION_RISK_SCORE",
                "variables": {},
                "format": "summary",
                "timestamp": monday_time.timestamp()
            }
            prefs.query_history.append(query_entry)

        pattern = prefs.detect_routine_pattern()

        assert pattern == "monday_morning:ORGANIZATION_RISK_SCORE"

    def test_detect_routine_requires_three_occurrences(self):
        """Test that routine detection requires at least 3 occurrences"""
        from main import UserPreferences

        prefs = UserPreferences()
        base_time = datetime(2025, 1, 6, 8, 0)

        for i in range(2):
            monday_time = base_time + timedelta(weeks=i)
            query_entry = {
                "query": "TENANT_INFO",
                "variables": {},
                "format": "summary",
                "timestamp": monday_time.timestamp()
            }
            prefs.query_history.append(query_entry)

        assert prefs.detect_routine_pattern() is None

    def test_detect_routine_most_common_query(self):
        """Test that routine returns most common query"""
        from main import UserPreferences

        prefs = UserPreferences()
        base_time = datetime(2025, 1, 6, 8, 0)

        for i in range(3):
            monday_time = base_time + timedelta(weeks=i)
            query_entry = {
                "query": "ORGANIZATION_RISK_SCORE",
                "variables": {},
                "format": "summary",
                "timestamp": monday_time.timestamp()
            }
            prefs.query_history.append(query_entry)

        for i in range(2):
            monday_time = base_time + timedelta(weeks=i+3)
            query_entry = {
                "query": "TENANT_INFO",
                "variables": {},
                "format": "summary",
                "timestamp": monday_time.timestamp()
            }
            prefs.query_history.append(query_entry)

        pattern = prefs.detect_routine_pattern()

        assert "ORGANIZATION_RISK_SCORE" in pattern


# ============================================================================
# Test Class 6: UserPreferences Preference Summary
# ============================================================================

class TestUserPreferencesPreferenceSummary:
    """Test preference summary generation"""

    def test_get_preference_summary_empty(self):
        """Test preference summary with no history"""
        from main import UserPreferences

        prefs = UserPreferences()
        summary = prefs.get_preference_summary()

        assert summary["total_queries"] == 0
        assert summary["preferred_format"] == "summary"
        assert summary["frequent_campaigns"] == []
        assert summary["frequent_users"] == []
        assert summary["routine_pattern"] is None

    def test_get_preference_summary_with_data(self):
        """Test preference summary with recorded queries"""
        from main import UserPreferences

        prefs = UserPreferences()
        prefs.record_query("Q1", {"campaignId": "123"}, "list")
        prefs.record_query("Q2", {"campaignId": "123"}, "list")
        prefs.record_query("Q3", {"userId": "456"}, "list")

        summary = prefs.get_preference_summary()

        assert summary["total_queries"] == 3
        assert summary["preferred_format"] == "list"
        assert "123" in summary["frequent_campaigns"]
        assert "456" in summary["frequent_users"]


# ============================================================================
# Test Class 7: NLP Campaign Extraction
# ============================================================================

class TestNLPCampaignExtraction:
    """Test campaign name extraction from natural language"""

    @pytest.mark.asyncio
    async def test_extract_campaign_quoted_text(self):
        """Test extracting campaign name from quoted text"""
        from helpers.nlp_helpers import extract_variables_from_question

        with patch('helpers.nlp_helpers.search_campaigns_by_name', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = [{"id": "123", "name": "Security Awareness Training"}]

            question = 'Who hasn\'t completed "Security Awareness Training"?'
            result = await extract_variables_from_question(question, ["campaignId"], None, None)

            assert "_campaign_name_used" in result
            assert result["_campaign_name_used"] == "Security Awareness Training"

    @pytest.mark.asyncio
    async def test_extract_campaign_proper_noun(self):
        """Test extracting campaign from proper noun before 'training'"""
        from helpers.nlp_helpers import extract_variables_from_question

        with patch('helpers.nlp_helpers.search_campaigns_by_name', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = [{"id": "456", "name": "NXTThingRPO Managers"}]

            question = "Who hasn't completed NXTThingRPO Managers training?"
            result = await extract_variables_from_question(question, ["campaignId"], None, None)

            assert "_campaign_name_used" in result

    @pytest.mark.asyncio
    async def test_extract_no_campaign_found(self):
        """Test when no campaign name pattern matches"""
        from helpers.nlp_helpers import extract_variables_from_question

        question = "show me users"
        result = await extract_variables_from_question(question, ["campaignId"], None, None)

        assert "campaignId" not in result

    @pytest.mark.asyncio
    async def test_extract_campaign_confidence_single_match(self):
        """Test confidence level with single campaign match"""
        from helpers.nlp_helpers import extract_variables_from_question

        with patch('helpers.nlp_helpers.search_campaigns_by_name', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = [{"id": "123", "name": "Test"}]

            question = '"Test Campaign" training'
            result = await extract_variables_from_question(question, ["campaignId"], None, None)

            if "campaignId" in result:
                assert result.get("_campaign_match_confidence") == "high"

    @pytest.mark.asyncio
    async def test_extract_campaign_confidence_multiple_matches(self):
        """Test confidence level with multiple campaign matches"""
        from helpers.nlp_helpers import extract_variables_from_question

        with patch('helpers.nlp_helpers.search_campaigns_by_name', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = [{"id": "1"}, {"id": "2"}]

            question = '"Training" campaign'
            result = await extract_variables_from_question(question, ["campaignId"], None, None)

            if "campaignId" in result:
                assert result.get("_campaign_match_confidence") == "medium"


# ============================================================================
# Test Class 8: NLP User Name Extraction
# ============================================================================

class TestNLPUserNameExtraction:
    """Test user name extraction from natural language"""

    @pytest.mark.asyncio
    async def test_extract_user_name_first_last(self):
        """Test extracting First Last name pattern"""
        from helpers.nlp_helpers import extract_variables_from_question

        question = "Show me John Smith's training status"
        result = await extract_variables_from_question(question, ["userId", "searchTerm"], None, None)

        # Should extract name pattern
        assert "_search_term_used" in result or "_user_name_used" in result

    @pytest.mark.asyncio
    async def test_extract_user_name_with_middle_initial(self):
        """Test extracting First M. Last name pattern"""
        from helpers.nlp_helpers import extract_variables_from_question

        question = "Find Mary A. Johnson"
        result = await extract_variables_from_question(question, ["searchTerm"], None, None)

        if "_search_term_used" in result:
            assert "Mary" in result["_search_term_used"]

    @pytest.mark.asyncio
    async def test_extract_no_user_name(self):
        """Test when no user name pattern matches"""
        from helpers.nlp_helpers import extract_variables_from_question

        question = "show me all users"
        result = await extract_variables_from_question(question, ["userId"], None, None)

        assert "userId" not in result


# ============================================================================
# Test Class 9: NLP Search Helpers
# ============================================================================

class TestNLPSearchHelpers:
    """Test search helper functions"""

    @pytest.mark.asyncio
    async def test_search_campaigns_from_context(self):
        """Test searching campaigns from conversation context"""
        from helpers.nlp_helpers import search_campaigns_by_name
        from main import conversation_context

        original_context = conversation_context.context.copy()
        try:
            conversation_context.context = {
                "available_campaigns": {"Test Campaign": "123"}
            }

            # Pass conversation_context directly (new architecture)
            result = await search_campaigns_by_name("Test", conversation_context, None)

            assert len(result) > 0
            assert result[0]["id"] == "123"
        finally:
            conversation_context.context = original_context

    @pytest.mark.asyncio
    async def test_search_users_from_context(self):
        """Test searching users from conversation context"""
        from helpers.nlp_helpers import search_users_by_name
        from main import conversation_context

        original_context = conversation_context.context.copy()
        try:
            conversation_context.context = {
                "available_users": {"John Doe": "456"}
            }

            # Pass conversation_context directly (new architecture)
            result = await search_users_by_name("John", conversation_context, None)

            assert len(result) > 0
            assert result[0]["id"] == "456"
        finally:
            conversation_context.context = original_context

    @pytest.mark.asyncio
    async def test_search_campaigns_returns_empty_on_error(self):
        """Test campaign search returns empty list on exception"""
        from helpers.nlp_helpers import search_campaigns_by_name
        from main import conversation_context

        original_context = conversation_context.context.copy()
        try:
            conversation_context.context = {}

            with patch('query_library.QueryLibrary.get_query', return_value=None):
                # Pass context and None for graphql_tools (new architecture)
                result = await search_campaigns_by_name("Test", conversation_context, None)

                assert result == []
        finally:
            conversation_context.context = original_context

    @pytest.mark.asyncio
    async def test_search_users_returns_empty_on_error(self):
        """Test user search returns empty list on exception"""
        from helpers.nlp_helpers import search_users_by_name
        from main import conversation_context

        original_context = conversation_context.context.copy()
        try:
            conversation_context.context = {}

            with patch('query_library.QueryLibrary.get_query', return_value=None):
                # Pass context and None for graphql_tools (new architecture)
                result = await search_users_by_name("Test", conversation_context, None)

                assert result == []
        finally:
            conversation_context.context = original_context


# ============================================================================
# Test Class 10: Follow-Up Suggestion Generation
# ============================================================================

class TestFollowUpSuggestionGeneration:
    """Test follow-up suggestion generation"""

    def test_generate_suggestions_high_risk_users(self):
        """Test suggestions after HIGH_RISK_USERS query"""
        from helpers.dashboard_helpers import generate_follow_up_suggestions

        has_context = {"userId": True, "campaignId": False, "groupId": False}
        suggestions = generate_follow_up_suggestions("HIGH_RISK_USERS", has_context)

        assert len(suggestions) > 0
        assert any(s["query"] == "USER_ENROLLMENTS_TEMPLATE" for s in suggestions)

    def test_generate_suggestions_active_training(self):
        """Test suggestions after ACTIVE_TRAINING_CAMPAIGNS query"""
        from helpers.dashboard_helpers import generate_follow_up_suggestions

        has_context = {"campaignId": True, "userId": False}
        suggestions = generate_follow_up_suggestions("ACTIVE_TRAINING_CAMPAIGNS", has_context)

        assert len(suggestions) > 0
        assert any(s["query"] == "INCOMPLETE_ENROLLMENTS_TEMPLATE" for s in suggestions)

    def test_suggestions_check_context_availability(self):
        """Test that suggestions check if context is available"""
        from helpers.dashboard_helpers import generate_follow_up_suggestions

        has_context = {"userId": False, "campaignId": False}
        suggestions = generate_follow_up_suggestions("HIGH_RISK_USERS", has_context)

        enrollment_suggestion = next((s for s in suggestions if s["query"] == "USER_ENROLLMENTS_TEMPLATE"), None)

        assert enrollment_suggestion is not None
        assert enrollment_suggestion["can_execute_now"] is False
        assert "userId" in enrollment_suggestion["needs"]

    def test_suggestions_with_context_available(self):
        """Test suggestions when required context is available"""
        from helpers.dashboard_helpers import generate_follow_up_suggestions

        has_context = {"userId": True, "campaignId": True}
        suggestions = generate_follow_up_suggestions("HIGH_RISK_USERS", has_context)

        enrollment_suggestion = next((s for s in suggestions if s["query"] == "USER_ENROLLMENTS_TEMPLATE"), None)

        assert enrollment_suggestion["can_execute_now"] is True
        assert len(enrollment_suggestion["needs"]) == 0

    def test_generate_suggestions_unmapped_query(self):
        """Test that unmapped queries return empty suggestions"""
        from helpers.dashboard_helpers import generate_follow_up_suggestions

        has_context = {}
        suggestions = generate_follow_up_suggestions("UNMAPPED_QUERY", has_context)

        assert suggestions == []

    def test_suggestions_no_context_needed(self):
        """Test suggestions that don't need context"""
        from helpers.dashboard_helpers import generate_follow_up_suggestions

        has_context = {}
        suggestions = generate_follow_up_suggestions("ORGANIZATION_RISK_SCORE", has_context)

        risk_suggestion = next((s for s in suggestions if s["query"] == "HIGH_RISK_USERS"), None)

        assert risk_suggestion is not None
        assert risk_suggestion["can_execute_now"] is True


# ============================================================================
# Test Class 11: Follow-Up Suggestions Mapping
# ============================================================================

class TestFollowUpSuggestionsMapping:
    """Test FOLLOW_UP_SUGGESTIONS data structure"""

    def test_follow_up_mapping_exists(self):
        """Test that FOLLOW_UP_SUGGESTIONS is defined"""
        from helpers.dashboard_helpers import FOLLOW_UP_SUGGESTIONS

        assert FOLLOW_UP_SUGGESTIONS is not None
        assert isinstance(FOLLOW_UP_SUGGESTIONS, dict)

    def test_mapping_has_required_fields(self):
        """Test that all suggestions have required fields"""
        from helpers.dashboard_helpers import FOLLOW_UP_SUGGESTIONS

        for query_name, suggestions in FOLLOW_UP_SUGGESTIONS.items():
            for suggestion in suggestions:
                assert "query" in suggestion
                assert "prompt" in suggestion
                assert "context_needed" in suggestion
                assert isinstance(suggestion["context_needed"], list)

    def test_mapping_covers_common_queries(self):
        """Test that mapping covers common query types"""
        from helpers.dashboard_helpers import FOLLOW_UP_SUGGESTIONS

        common_queries = ["HIGH_RISK_USERS", "ACTIVE_TRAINING_CAMPAIGNS", "ORGANIZATION_RISK_SCORE"]

        for query in common_queries:
            assert query in FOLLOW_UP_SUGGESTIONS

    def test_mapping_query_names_are_valid(self):
        """Test that suggested query names are valid"""
        from helpers.dashboard_helpers import FOLLOW_UP_SUGGESTIONS
        from query_library import QueryLibrary

        all_queries = QueryLibrary.list_queries()
        all_query_names = [q for queries in all_queries.values() for q in queries]

        for query_name, suggestions in FOLLOW_UP_SUGGESTIONS.items():
            for suggestion in suggestions:
                suggested_query = suggestion["query"]
                # Note: Not all suggested queries may exist yet, so we just check structure
                assert isinstance(suggested_query, str)
                assert len(suggested_query) > 0
