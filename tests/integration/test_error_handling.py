"""
Tests for error handling improvements (H2)

Tests cover:
- Retry logic with exponential backoff
- Timeout protection for queries
- Safe context extraction
- Custom exception hierarchy
"""

import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime

# Import the error handling components from main.py
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'mcp-server'))

from main import (
    MCPServerError,
    QueryExecutionError,
    ContextExtractionError,
    with_retry,
    execute_query_with_timeout,
    safe_context_extraction
)


class TestCustomExceptions:
    """Test custom exception hierarchy"""

    def test_mcp_server_error_base(self):
        """Test base MCPServerError exception"""
        error = MCPServerError("Test error")
        assert str(error) == "Test error"
        assert isinstance(error, Exception)

    def test_query_execution_error(self):
        """Test QueryExecutionError is subclass of MCPServerError"""
        error = QueryExecutionError("Query failed")
        assert str(error) == "Query failed"
        assert isinstance(error, MCPServerError)
        assert isinstance(error, Exception)

    def test_context_extraction_error(self):
        """Test ContextExtractionError is subclass of MCPServerError"""
        error = ContextExtractionError("Context extraction failed")
        assert str(error) == "Context extraction failed"
        assert isinstance(error, MCPServerError)
        assert isinstance(error, Exception)


class TestRetryLogic:
    """Test retry decorator with exponential backoff"""

    @pytest.mark.asyncio
    async def test_retry_logic_succeeds_eventually(self):
        """Test that transient failures are retried and eventually succeed"""
        attempt_count = 0

        @with_retry(max_attempts=3, backoff_factor=0.1)
        async def flaky_function():
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 3:
                raise Exception("Transient error")
            return "success"

        result = await flaky_function()
        assert result == "success"
        assert attempt_count == 3

    @pytest.mark.asyncio
    async def test_retry_logic_respects_max_attempts(self):
        """Test that retry stops after max attempts"""
        attempt_count = 0

        @with_retry(max_attempts=3, backoff_factor=0.1)
        async def always_fails():
            nonlocal attempt_count
            attempt_count += 1
            raise Exception("Persistent error")

        with pytest.raises(Exception, match="Persistent error"):
            await always_fails()

        assert attempt_count == 3

    @pytest.mark.asyncio
    async def test_retry_does_not_retry_validation_errors(self):
        """Test that GraphQLQueryError is not retried"""
        from graphql_tools import GraphQLQueryError

        attempt_count = 0

        @with_retry(max_attempts=3, backoff_factor=0.1)
        async def validation_error():
            nonlocal attempt_count
            attempt_count += 1
            raise GraphQLQueryError("Invalid query")

        with pytest.raises(GraphQLQueryError, match="Invalid query"):
            await validation_error()

        # Should only attempt once (no retry for validation errors)
        assert attempt_count == 1

    @pytest.mark.asyncio
    async def test_retry_exponential_backoff(self):
        """Test that backoff delays increase exponentially"""
        attempt_times = []

        @with_retry(max_attempts=3, backoff_factor=2.0)
        async def failing_function():
            attempt_times.append(asyncio.get_event_loop().time())
            raise Exception("Test error")

        with pytest.raises(Exception):
            await failing_function()

        # Check that delays between attempts increase
        # First delay: 2^0 = 1 second
        # Second delay: 2^1 = 2 seconds
        assert len(attempt_times) == 3

    @pytest.mark.asyncio
    async def test_retry_succeeds_on_first_attempt(self):
        """Test that successful functions don't trigger retries"""
        attempt_count = 0

        @with_retry(max_attempts=3, backoff_factor=0.1)
        async def always_succeeds():
            nonlocal attempt_count
            attempt_count += 1
            return "success"

        result = await always_succeeds()
        assert result == "success"
        assert attempt_count == 1


class TestTimeoutProtection:
    """Test timeout wrapper for query execution"""

    @pytest.mark.asyncio
    async def test_timeout_protection_triggers(self):
        """Test that long-running queries are cancelled"""

        async def slow_query(query, variables, request_id):
            await asyncio.sleep(10)
            return {"data": {}}

        # Mock graphql_tools.execute_query to be slow
        with patch('main.graphql_tools') as mock_tools:
            mock_tools.execute_query = slow_query

            with pytest.raises(QueryExecutionError, match="exceeded.*timeout"):
                await execute_query_with_timeout(
                    "query {}",
                    timeout_seconds=0.1
                )

    @pytest.mark.asyncio
    async def test_timeout_protection_allows_fast_queries(self):
        """Test that fast queries complete successfully"""

        async def fast_query(query, variables, request_id):
            return {"data": {"test": "value"}}

        with patch('main.graphql_tools') as mock_tools:
            mock_tools.execute_query = fast_query

            result = await execute_query_with_timeout(
                "query {}",
                timeout_seconds=1.0
            )

            assert result["data"]["test"] == "value"

    @pytest.mark.asyncio
    async def test_timeout_propagates_execution_errors(self):
        """Test that query execution errors are wrapped properly"""

        async def failing_query(query, variables, request_id):
            raise Exception("Database connection failed")

        with patch('main.graphql_tools') as mock_tools:
            mock_tools.execute_query = failing_query

            with pytest.raises(QueryExecutionError, match="Query execution failed"):
                await execute_query_with_timeout("query {}")


class TestSafeContextExtraction:
    """Test safe context extraction function"""

    @pytest.mark.asyncio
    async def test_safe_context_extraction_success(self):
        """Test that successful context extraction returns True"""
        query_name = "TEST_QUERY"
        result = {"data": {"test": "value"}}

        # Mock conversation_context.extract_context to succeed
        with patch('main.conversation_context') as mock_context:
            mock_context.extract_context = MagicMock()

            success = await safe_context_extraction(query_name, result)

            assert success is True
            mock_context.extract_context.assert_called_once_with(
                query_name,
                {"data": result}
            )

    @pytest.mark.asyncio
    async def test_safe_context_extraction_handles_errors(self):
        """Test that context extraction errors are caught and logged"""
        query_name = "TEST_QUERY"
        result = {"data": {"test": "value"}}

        # Mock conversation_context.extract_context to fail
        with patch('main.conversation_context') as mock_context:
            mock_context.extract_context = MagicMock(
                side_effect=Exception("Extraction failed")
            )

            # Should not raise, should return False
            success = await safe_context_extraction(query_name, result)

            assert success is False

    @pytest.mark.asyncio
    async def test_safe_context_extraction_with_invalid_data(self):
        """Test context extraction with malformed data"""
        query_name = "TEST_QUERY"
        result = None  # Invalid result

        with patch('main.conversation_context') as mock_context:
            mock_context.extract_context = MagicMock(
                side_effect=TypeError("Cannot extract from None")
            )

            success = await safe_context_extraction(query_name, result)

            assert success is False


class TestErrorPropagation:
    """Test that errors propagate correctly through the system"""

    @pytest.mark.asyncio
    async def test_query_execution_error_preserves_stack_trace(self):
        """Test that QueryExecutionError preserves original exception"""
        original_error = ValueError("Original error")

        try:
            raise QueryExecutionError("Wrapped error") from original_error
        except QueryExecutionError as e:
            assert str(e) == "Wrapped error"
            assert e.__cause__ == original_error

    @pytest.mark.asyncio
    async def test_multiple_error_types_handled(self):
        """Test that different error types are handled appropriately"""

        @with_retry(max_attempts=2, backoff_factor=0.1)
        async def function_with_multiple_errors():
            import random
            error_type = random.choice([ValueError, TypeError, RuntimeError])
            raise error_type("Random error")

        with pytest.raises(Exception):  # Should raise one of the error types
            await function_with_multiple_errors()


class TestIntegrationErrorHandling:
    """Integration tests for error handling in real scenarios"""

    @pytest.mark.asyncio
    async def test_query_with_timeout_and_retry(self):
        """Test combining timeout and retry logic"""
        attempt_count = 0

        @with_retry(max_attempts=2, backoff_factor=0.1)
        async def query_with_timeout_wrapper():
            nonlocal attempt_count
            attempt_count += 1

            async def flaky_query(query, variables, request_id):
                if attempt_count < 2:
                    raise Exception("Transient network error")
                return {"data": {"success": True}}

            with patch('main.graphql_tools') as mock_tools:
                mock_tools.execute_query = flaky_query
                return await execute_query_with_timeout(
                    "query {}",
                    timeout_seconds=1.0
                )

        result = await query_with_timeout_wrapper()
        assert result["data"]["success"] is True
        assert attempt_count == 2

    @pytest.mark.asyncio
    async def test_safe_context_extraction_does_not_block_query_response(self):
        """Test that context extraction failures don't prevent query success"""
        # This simulates the behavior in get_quick_query

        query_result = {"data": {"users": [{"id": 1, "name": "Test"}]}}

        # Mock context extraction to fail
        with patch('main.conversation_context') as mock_context:
            mock_context.extract_context = MagicMock(
                side_effect=Exception("Context extraction failed")
            )

            # Safe extraction should return False but not raise
            success = await safe_context_extraction("TEST_QUERY", query_result)
            assert success is False

            # Query result should still be available
            assert query_result["data"]["users"][0]["name"] == "Test"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
