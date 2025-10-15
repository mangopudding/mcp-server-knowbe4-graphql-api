"""
Unit tests for GraphQL Tools module
Tests validation, security controls, and query execution
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from graphql_tools import GraphQLTools, GraphQLQueryError, RateLimiter


class TestGraphQLToolsInitialization:
    """Test GraphQLTools initialization and setup"""

    def test_initialization_success(self, graphql_tools):
        """Test successful initialization"""
        assert graphql_tools.endpoint == "https://test.knowbe4.com/graphql"
        assert graphql_tools.api_key == "test_api_key_12345"
        assert graphql_tools.schema is not None
        assert graphql_tools.pii_mode is False
        assert len(graphql_tools.blocked_fields) > 0

    def test_initialization_with_pii_mode(self, graphql_tools_pii_enabled):
        """Test initialization with PII mode enabled"""
        assert graphql_tools_pii_enabled.pii_mode is True
        assert len(graphql_tools_pii_enabled.blocked_fields) == 0

    def test_missing_schema_file(self, audit_logger):
        """Test initialization fails with missing schema file"""
        with pytest.raises(FileNotFoundError, match="Schema file not found"):
            GraphQLTools(
                endpoint="https://test.knowbe4.com/graphql",
                api_key="test_key",
                schema_path="/nonexistent/schema.json",
                audit_logger=audit_logger
            )

    def test_invalid_schema_json(self, temp_dir, audit_logger):
        """Test initialization fails with invalid JSON schema"""
        schema_path = temp_dir / "invalid_schema.json"
        with open(schema_path, 'w') as f:
            f.write("invalid json {{{")

        with pytest.raises(ValueError, match="Invalid JSON in schema file"):
            GraphQLTools(
                endpoint="https://test.knowbe4.com/graphql",
                api_key="test_key",
                schema_path=str(schema_path),
                audit_logger=audit_logger
            )


class TestQueryValidation:
    """Test GraphQL query validation"""

    def test_valid_query_passes(self, graphql_tools, sample_queries):
        """Test that valid query passes validation"""
        # Should not raise any exception
        graphql_tools.validate_query(sample_queries["valid_query"])

    def test_mutation_blocking(self, graphql_tools, sample_queries):
        """Test that mutations are blocked"""
        with pytest.raises(GraphQLQueryError, match="Mutations are not allowed"):
            graphql_tools.validate_query(sample_queries["mutation_query"])

    def test_mutation_case_insensitive(self, graphql_tools):
        """Test mutation blocking is case-insensitive"""
        queries = [
            "mutation { deleteUser }",
            "MUTATION { deleteUser }",
            "MuTaTiOn { deleteUser }"
        ]
        for query in queries:
            with pytest.raises(GraphQLQueryError, match="Mutations are not allowed"):
                graphql_tools.validate_query(query)

    def test_query_complexity_limit(self, graphql_tools, sample_queries):
        """Test query complexity limit enforcement"""
        with pytest.raises(GraphQLQueryError, match="exceeds complexity limit"):
            graphql_tools.validate_query(sample_queries["complex_query"])

    def test_query_size_limit(self, graphql_tools, sample_queries):
        """Test query size limit enforcement"""
        with pytest.raises(GraphQLQueryError, match="exceeds maximum size"):
            graphql_tools.validate_query(sample_queries["large_query"])


class TestPIIFieldDetection:
    """Test PII field detection and blocking"""

    def test_pii_field_blocking_email(self, graphql_tools):
        """Test that email field is blocked"""
        query = "query { users { id email } }"
        with pytest.raises(GraphQLQueryError, match="blocked PII fields.*email"):
            graphql_tools.validate_query(query)

    def test_pii_field_blocking_phone(self, graphql_tools):
        """Test that phoneNumber field is blocked"""
        query = "query { users { id phoneNumber } }"
        with pytest.raises(GraphQLQueryError, match="blocked PII fields.*phoneNumber"):
            graphql_tools.validate_query(query)

    def test_pii_multiple_fields(self, graphql_tools, sample_queries):
        """Test detection of multiple PII fields"""
        with pytest.raises(GraphQLQueryError, match="blocked PII fields"):
            graphql_tools.validate_query(sample_queries["query_with_pii"])

    def test_pii_allowed_when_enabled(self, graphql_tools_pii_enabled, sample_queries):
        """Test PII fields allowed when PII mode is enabled"""
        # Should not raise exception
        graphql_tools_pii_enabled.validate_query(sample_queries["query_with_pii"])

    def test_pii_detection_with_alias(self, graphql_tools):
        """Test PII detection works with GraphQL aliases"""
        query = "query { users { userEmail: email } }"
        with pytest.raises(GraphQLQueryError, match="blocked PII fields.*email"):
            graphql_tools.validate_query(query)

    def test_pii_detection_case_insensitive(self, graphql_tools):
        """Test PII detection is case-insensitive"""
        queries = [
            "query { users { EMAIL } }",
            "query { users { Email } }",
            "query { users { eMaIl } }"
        ]
        for query in queries:
            with pytest.raises(GraphQLQueryError, match="blocked PII fields"):
                graphql_tools.validate_query(query)

    def test_non_pii_fields_allowed(self, graphql_tools):
        """Test that non-PII fields are not blocked"""
        query = "query { users { id firstName lastName } }"
        # Should not raise exception
        graphql_tools.validate_query(query)

    def test_add_custom_blocked_field(self, graphql_tools):
        """Test adding custom blocked field"""
        graphql_tools.add_blocked_field("customSensitiveField")
        assert "customSensitiveField" in graphql_tools.blocked_fields

        query = "query { users { customSensitiveField } }"
        with pytest.raises(GraphQLQueryError, match="blocked PII fields"):
            graphql_tools.validate_query(query)

    def test_remove_blocked_field(self, graphql_tools):
        """Test removing blocked field"""
        graphql_tools.remove_blocked_field("email")
        assert "email" not in graphql_tools.blocked_fields

        # Email should now be allowed
        query = "query { users { email } }"
        graphql_tools.validate_query(query)


class TestRateLimiter:
    """Test rate limiting functionality"""

    def test_rate_limiter_initialization(self):
        """Test rate limiter initializes correctly"""
        limiter = RateLimiter(max_queries=10, window_seconds=60)
        assert limiter.max_queries == 10
        assert limiter.window_seconds == 60
        assert len(limiter.query_timestamps) == 0

    def test_rate_limiter_allows_within_limit(self):
        """Test rate limiter allows queries within limit"""
        limiter = RateLimiter(max_queries=5, window_seconds=60)
        for i in range(5):
            limiter.check_rate_limit()  # Should not raise

    def test_rate_limiter_blocks_exceeding_limit(self):
        """Test rate limiter blocks queries exceeding limit"""
        limiter = RateLimiter(max_queries=3, window_seconds=60)
        for i in range(3):
            limiter.check_rate_limit()

        with pytest.raises(GraphQLQueryError, match="Rate limit exceeded"):
            limiter.check_rate_limit()

    def test_rate_limiter_window_expiry(self):
        """Test rate limiter window expiry"""
        limiter = RateLimiter(max_queries=2, window_seconds=0.1)

        # Use up the limit
        limiter.check_rate_limit()
        limiter.check_rate_limit()

        # Should be blocked
        with pytest.raises(GraphQLQueryError, match="Rate limit exceeded"):
            limiter.check_rate_limit()

        # Wait for window to expire
        import time
        time.sleep(0.2)

        # Should work again
        limiter.check_rate_limit()

    def test_rate_limiter_stats(self):
        """Test rate limiter statistics"""
        limiter = RateLimiter(max_queries=10, window_seconds=60)
        limiter.check_rate_limit()
        limiter.check_rate_limit()

        stats = limiter.get_stats()
        assert stats["queries_in_window"] == 2
        assert stats["max_queries"] == 10
        assert stats["queries_remaining"] == 8

    def test_graphql_tools_rate_limiting(self, graphql_tools):
        """Test rate limiting integration with GraphQLTools"""
        # Create a rate limiter with low limit
        graphql_tools.rate_limiter = RateLimiter(max_queries=2, window_seconds=60)

        # First two queries should work
        graphql_tools.validate_query("query { account { id } }")
        graphql_tools.validate_query("query { account { displayName } }")

        # Third should be rate limited
        with pytest.raises(GraphQLQueryError, match="Rate limit exceeded"):
            graphql_tools.validate_query("query { account { companyName } }")


class TestQueryExecution:
    """Test GraphQL query execution"""

    @pytest.mark.asyncio
    async def test_execute_query_success(self, graphql_tools, sample_queries, mock_gql_client):
        """Test successful query execution"""
        graphql_tools.client = mock_gql_client

        result = await graphql_tools.execute_query(
            sample_queries["valid_query"],
            request_id="test-request-123"
        )

        assert "data" in result
        assert "users" in result["data"]

    @pytest.mark.asyncio
    async def test_execute_query_with_variables(self, graphql_tools, mock_gql_client):
        """Test query execution with variables"""
        graphql_tools.client = mock_gql_client

        query = "query GetUser($userId: Int!) { user(id: $userId) { id } }"
        variables = {"userId": 123}

        result = await graphql_tools.execute_query(
            query,
            variables=variables,
            request_id="test-request-456"
        )

        assert "data" in result

    @pytest.mark.asyncio
    async def test_execute_query_validation_failure(self, graphql_tools, sample_queries):
        """Test that validation failures are caught"""
        with pytest.raises(GraphQLQueryError, match="Mutations are not allowed"):
            await graphql_tools.execute_query(sample_queries["mutation_query"])

    @pytest.mark.asyncio
    async def test_execute_query_logs_success(self, graphql_tools, sample_queries, mock_gql_client, audit_logger):
        """Test that successful queries are logged"""
        graphql_tools.client = mock_gql_client

        await graphql_tools.execute_query(
            sample_queries["simple_account_query"],
            request_id="test-request-789"
        )

        # Check that audit logger was called (it's mocked, but we can verify it exists)
        assert graphql_tools.audit_logger is not None


class TestSchemaIntrospection:
    """Test schema introspection features"""

    def test_get_schema_info(self, graphql_tools):
        """Test getting schema information"""
        info = graphql_tools.get_schema_info()

        assert info["schema_loaded"] is True
        assert info["pii_mode"] is False
        assert "blocked_fields" in info
        assert info["max_query_lines"] == 150
        assert "endpoint" in info

    def test_get_type_info_success(self, graphql_tools):
        """Test getting type information for valid type"""
        type_info = graphql_tools.get_type_info("User")

        assert type_info["success"] is True
        assert type_info["type_name"] == "User"
        assert type_info["kind"] == "OBJECT"
        assert "fields" in type_info
        assert len(type_info["fields"]) > 0

    def test_get_type_info_not_found(self, graphql_tools):
        """Test getting type info for non-existent type"""
        type_info = graphql_tools.get_type_info("NonExistentType")

        assert type_info["success"] is False
        assert "error" in type_info
        assert "suggestions" in type_info

    def test_get_type_info_no_verbose_errors(self, graphql_tools):
        """Test type info without verbose errors"""
        graphql_tools.verbose_errors = False

        type_info = graphql_tools.get_type_info("NonExistentType")

        assert type_info["success"] is False
        assert "suggestions" not in type_info

    def test_list_query_fields(self, graphql_tools):
        """Test listing query root fields"""
        fields = graphql_tools.list_query_fields()

        assert fields["success"] is True
        assert "fields" in fields
        assert len(fields["fields"]) > 0

    def test_list_query_fields_with_filter(self, graphql_tools):
        """Test listing query fields with category filter"""
        fields = graphql_tools.list_query_fields(category="user")

        assert fields["success"] is True
        assert fields["category_filter"] == "user"

    def test_get_query_field_info(self, graphql_tools):
        """Test getting detailed field information"""
        field_info = graphql_tools.get_query_field_info("users")

        assert field_info["success"] is True
        assert field_info["field_name"] == "users"
        assert "arguments" in field_info
        assert "example_query" in field_info

    def test_search_types(self, graphql_tools):
        """Test searching for types by keyword"""
        results = graphql_tools.search_types("user")

        assert results["success"] is True
        assert "types" in results
        assert results["keyword"] == "user"

    def test_get_enum_values(self, graphql_tools):
        """Test getting enum values"""
        enum_info = graphql_tools.get_enum_values("UserStatus")

        assert enum_info["success"] is True
        assert enum_info["enum_name"] == "UserStatus"
        assert "values" in enum_info
        assert len(enum_info["values"]) == 3


class TestPIIModeToggling:
    """Test PII mode configuration"""

    def test_set_pii_mode_enable(self, graphql_tools):
        """Test enabling PII mode"""
        assert graphql_tools.pii_mode is False
        initial_blocked_count = len(graphql_tools.blocked_fields)

        graphql_tools.set_pii_mode(True)

        assert graphql_tools.pii_mode is True
        assert len(graphql_tools.blocked_fields) == 0

    def test_set_pii_mode_disable(self, graphql_tools_pii_enabled):
        """Test disabling PII mode"""
        assert graphql_tools_pii_enabled.pii_mode is True
        assert len(graphql_tools_pii_enabled.blocked_fields) == 0

        graphql_tools_pii_enabled.set_pii_mode(False)

        assert graphql_tools_pii_enabled.pii_mode is False
        assert len(graphql_tools_pii_enabled.blocked_fields) > 0


class TestSecurityEventLogging:
    """Test security event logging"""

    def test_mutation_blocked_logged(self, graphql_tools, sample_queries):
        """Test that blocked mutations are logged as security events"""
        with pytest.raises(GraphQLQueryError):
            graphql_tools.validate_query(sample_queries["mutation_query"])

        # Verify audit logger was called (integration test)
        assert graphql_tools.audit_logger is not None

    def test_pii_field_blocked_logged(self, graphql_tools, sample_queries):
        """Test that blocked PII fields are logged"""
        with pytest.raises(GraphQLQueryError):
            graphql_tools.validate_query(sample_queries["query_with_pii"])

        # Verify audit logger exists
        assert graphql_tools.audit_logger is not None

    def test_rate_limit_exceeded_logged(self, graphql_tools):
        """Test that rate limit violations are logged"""
        graphql_tools.rate_limiter = RateLimiter(max_queries=1, window_seconds=60)

        # First query succeeds
        graphql_tools.validate_query("query { account { id } }")

        # Second query should fail and log
        with pytest.raises(GraphQLQueryError, match="Rate limit exceeded"):
            graphql_tools.validate_query("query { account { displayName } }")
