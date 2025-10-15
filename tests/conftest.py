"""
Pytest configuration and fixtures for KnowBe4 MCP Server tests
"""

import os
import sys
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch
import pytest

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "mcp-server"))

from audit_logger import AuditLogger
from conversation_logger import ConversationLogger
from graphql_tools import GraphQLTools
from query_library import QueryLibrary, QueryCache


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_schema():
    """Mock GraphQL schema for testing"""
    return {
        "__schema": {
            "types": [
                {
                    "name": "Query",
                    "kind": "OBJECT",
                    "fields": [
                        {
                            "name": "users",
                            "description": "Get users",
                            "args": [
                                {
                                    "name": "first",
                                    "type": {"kind": "SCALAR", "name": "Int"}
                                }
                            ],
                            "type": {"kind": "OBJECT", "name": "UserConnection"}
                        },
                        {
                            "name": "account",
                            "description": "Get account info",
                            "args": [],
                            "type": {"kind": "OBJECT", "name": "Account"}
                        }
                    ]
                },
                {
                    "name": "User",
                    "kind": "OBJECT",
                    "fields": [
                        {"name": "id", "type": {"kind": "NON_NULL", "ofType": {"kind": "SCALAR", "name": "Int"}}},
                        {"name": "firstName", "type": {"kind": "SCALAR", "name": "String"}},
                        {"name": "lastName", "type": {"kind": "SCALAR", "name": "String"}},
                        {"name": "email", "type": {"kind": "SCALAR", "name": "String"}},
                        {"name": "phoneNumber", "type": {"kind": "SCALAR", "name": "String"}}
                    ]
                },
                {
                    "name": "Account",
                    "kind": "OBJECT",
                    "fields": [
                        {"name": "id", "type": {"kind": "SCALAR", "name": "Int"}},
                        {"name": "displayName", "type": {"kind": "SCALAR", "name": "String"}},
                        {"name": "companyName", "type": {"kind": "SCALAR", "name": "String"}}
                    ]
                },
                {
                    "name": "PhishingCampaign",
                    "kind": "OBJECT",
                    "fields": [
                        {"name": "id", "type": {"kind": "SCALAR", "name": "Int"}},
                        {"name": "name", "type": {"kind": "SCALAR", "name": "String"}},
                        {"name": "active", "type": {"kind": "SCALAR", "name": "Boolean"}}
                    ]
                },
                {
                    "name": "UserStatus",
                    "kind": "ENUM",
                    "enumValues": [
                        {"name": "ACTIVE", "description": "Active user"},
                        {"name": "ARCHIVED", "description": "Archived user"},
                        {"name": "SUSPENDED", "description": "Suspended user"}
                    ]
                }
            ]
        }
    }


@pytest.fixture
def schema_file(temp_dir, mock_schema):
    """Create a temporary schema file"""
    schema_path = temp_dir / "schema.json"
    with open(schema_path, 'w') as f:
        json.dump(mock_schema, f)
    return schema_path


@pytest.fixture
def audit_logger(temp_dir):
    """Create an AuditLogger instance for testing with proper cleanup (M3: FIX)"""
    log_dir = temp_dir / "audit"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = AuditLogger(log_dir=str(log_dir), console_output=False)

    yield logger

    # Proper cleanup to prevent ResourceWarning (M3: FIX)
    for handler in logger.logger.handlers[:]:
        handler.close()
        logger.logger.removeHandler(handler)


@pytest.fixture
def conversation_logger(temp_dir):
    """Create a ConversationLogger instance for testing with proper cleanup (M3: FIX)"""
    log_dir = temp_dir / "conversation"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = ConversationLogger(log_dir=str(log_dir), session_id="test-session")

    yield logger

    # Proper cleanup to prevent ResourceWarning (M3: FIX)
    for handler in logger.logger.handlers[:]:
        handler.close()
        logger.logger.removeHandler(handler)


@pytest.fixture
def graphql_tools(schema_file, audit_logger):
    """Create a GraphQLTools instance for testing"""
    tools = GraphQLTools(
        endpoint="https://test.knowbe4.com/graphql",
        api_key="test_api_key_12345",
        schema_path=str(schema_file),
        audit_logger=audit_logger,
        pii_mode=False,
        verbose_errors=True
    )

    # Mock the GQL client to avoid actual API calls
    tools.client = Mock()

    return tools


@pytest.fixture
def graphql_tools_pii_enabled(schema_file, audit_logger):
    """Create a GraphQLTools instance with PII mode enabled"""
    tools = GraphQLTools(
        endpoint="https://test.knowbe4.com/graphql",
        api_key="test_api_key_12345",
        schema_path=str(schema_file),
        audit_logger=audit_logger,
        pii_mode=True,
        verbose_errors=True
    )

    tools.client = Mock()
    return tools


@pytest.fixture
def query_cache():
    """Create a QueryCache instance for testing"""
    return QueryCache(default_ttl=300)


@pytest.fixture
def sample_queries():
    """Sample GraphQL queries for testing"""
    return {
        "valid_query": """
            query GetUsers {
                users(first: 10) {
                    nodes {
                        id
                        firstName
                        lastName
                    }
                }
            }
        """,
        "query_with_pii": """
            query GetUsersWithEmail {
                users(first: 10) {
                    nodes {
                        id
                        email
                        phoneNumber
                    }
                }
            }
        """,
        "mutation_query": """
            mutation DeleteUser {
                deleteUser(id: 123) {
                    success
                }
            }
        """,
        "complex_query": "\n".join([f"# Line {i}" for i in range(200)]),
        "large_query": "query { " + ("a" * 200000) + " }",
        "simple_account_query": """
            query {
                account {
                    id
                    displayName
                }
            }
        """
    }


@pytest.fixture
def sample_response():
    """Sample GraphQL response for testing"""
    return {
        "data": {
            "users": {
                "nodes": [
                    {"id": 1, "firstName": "John", "lastName": "Doe"},
                    {"id": 2, "firstName": "Jane", "lastName": "Smith"}
                ]
            }
        }
    }


@pytest.fixture
def mock_gql_client():
    """Create a mock GQL client that returns sample data"""
    client = Mock()

    # Mock the async context manager
    async_session = AsyncMock()
    async_session.execute = AsyncMock(return_value={
        "data": {
            "users": {
                "nodes": [
                    {"id": 1, "firstName": "John", "lastName": "Doe"}
                ]
            }
        }
    })

    client.__aenter__ = AsyncMock(return_value=async_session)
    client.__aexit__ = AsyncMock(return_value=None)

    return client


@pytest.fixture(autouse=True)
def reset_query_library_cache():
    """Reset the query library cache before each test"""
    # This ensures tests don't interfere with each other
    yield
    # Cleanup after test
    pass


@pytest.fixture
def mock_env(monkeypatch):
    """Mock environment variables"""
    monkeypatch.setenv("GRAPHQL_ENDPOINT", "https://test.knowbe4.com/graphql")
    monkeypatch.setenv("GRAPHQL_API_KEY", "test_api_key")
    monkeypatch.setenv("AUDIT_LOG_DIR", "logs/audit")
    monkeypatch.setenv("CONVERSATION_LOG_DIR", "logs/conversation")
    monkeypatch.setenv("PII_MODE", "false")
    monkeypatch.setenv("VERBOSE_ERRORS", "true")


# ============================================================================
# Advanced Intelligence Feature Fixtures
# ============================================================================

@pytest.fixture
def user_preferences():
    """Create a UserPreferences instance for testing"""
    # Import here to avoid circular imports
    sys.path.insert(0, str(Path(__file__).parent.parent / "mcp-server"))
    from main import UserPreferences
    return UserPreferences(user_id="test-user")


@pytest.fixture
def conversation_context_with_entities():
    """Create ConversationContext with pre-populated entities"""
    sys.path.insert(0, str(Path(__file__).parent.parent / "mcp-server"))
    from main import ConversationContext

    context = ConversationContext()
    context.context = {
        "last_campaign_id": "123",
        "last_campaign_name": "Test Campaign",
        "available_campaigns": {
            "Security Awareness": "123",
            "Phishing Training": "456"
        },
        "last_user_id": "789",
        "available_users": {
            "John Doe": "789",
            "Jane Smith": "101"
        }
    }
    return context


@pytest.fixture
def mock_nlp_dependencies(monkeypatch):
    """Mock dependencies for NLP extraction testing"""
    async def mock_search_campaigns(name):
        if "security" in name.lower():
            return [{"id": "123", "name": "Security Awareness Training"}]
        return []

    async def mock_search_users(name):
        if "john" in name.lower():
            return [{"id": "789", "name": "John Doe"}]
        return []

    # These will be patched in individual tests as needed
    return {
        "search_campaigns": mock_search_campaigns,
        "search_users": mock_search_users
    }
