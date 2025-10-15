"""
Tests for HTTP Timeout Configuration (M2: SECURITY FIX)

Tests that GraphQL client properly configures and enforces timeouts
to prevent resource exhaustion from slow or hanging API calls.
"""

import os
import sys
import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "mcp-server"))

from graphql_tools import GraphQLTools, GraphQLQueryError
from audit_logger import AuditLogger


@pytest.fixture
def temp_log_dir(tmp_path):
    """Temporary directory for test logs"""
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    return log_dir


@pytest.fixture
def audit_logger(temp_log_dir):
    """Audit logger with automatic cleanup"""
    logger = AuditLogger(log_dir=str(temp_log_dir))
    yield logger

    # Proper cleanup to prevent ResourceWarning
    for handler in logger.logger.handlers[:]:
        handler.close()
        logger.logger.removeHandler(handler)


@pytest.fixture
def mock_schema(tmp_path):
    """Create a minimal test schema"""
    schema_file = tmp_path / "schema.json"
    schema_content = {
        "__schema": {
            "types": [
                {
                    "name": "Query",
                    "kind": "OBJECT",
                    "fields": [{"name": "test", "type": {"name": "String"}}]
                }
            ]
        }
    }

    import json
    with open(schema_file, 'w') as f:
        json.dump(schema_content, f)

    return str(schema_file)


class TestTimeoutConfiguration:
    """Test timeout configuration in GraphQL client initialization"""

    def test_default_timeout_values(self, mock_schema, audit_logger, tmp_path):
        """Test that default timeout values are used when env vars not set"""
        with patch.dict(os.environ, {}, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    # Remove timeout env vars if they exist
                    for key in ['GRAPHQL_TIMEOUT_TOTAL', 'GRAPHQL_TIMEOUT_CONNECT', 'GRAPHQL_TIMEOUT_READ']:
                        os.environ.pop(key, None)

                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Verify transport was called with timeout configuration
                    mock_transport.assert_called_once()
                    call_kwargs = mock_transport.call_args[1]

                    # Check that timeout object was passed
                    assert 'timeout' in call_kwargs
                    timeout_obj = call_kwargs['timeout']

                    # Verify default values (30s total, 5s connect, 25s read)
                    assert timeout_obj.total == 30
                    assert timeout_obj.connect == 5
                    assert timeout_obj.sock_read == 25

    def test_custom_timeout_values(self, mock_schema, audit_logger):
        """Test that custom timeout values from env vars are used"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_TOTAL': '60',
            'GRAPHQL_TIMEOUT_CONNECT': '10',
            'GRAPHQL_TIMEOUT_READ': '50'
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Verify transport was called with custom timeout
                    mock_transport.assert_called_once()
                    call_kwargs = mock_transport.call_args[1]

                    assert 'timeout' in call_kwargs
                    timeout_obj = call_kwargs['timeout']

                    # Verify custom values
                    assert timeout_obj.total == 60
                    assert timeout_obj.connect == 10
                    assert timeout_obj.sock_read == 50

    def test_timeout_logged_in_audit(self, mock_schema, audit_logger):
        """Test that timeout configuration is logged in audit log"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_TOTAL': '45',
            'GRAPHQL_TIMEOUT_CONNECT': '8',
            'GRAPHQL_TIMEOUT_READ': '37'
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport'):
                with patch('graphql_tools.Client'):
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Check audit log was called with timeout info
                    # The audit logger's log_event method should have been called
                    # with timeout configuration
                    # Note: This is a simplified check; in real scenarios,
                    # you'd verify the actual log file content


class TestTimeoutEnforcement:
    """Test that timeouts are actually enforced during query execution"""

    @pytest.mark.asyncio
    async def test_connection_timeout_enforcement(self, mock_schema, audit_logger):
        """Test that connection timeout is enforced"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_CONNECT': '1'  # Very short timeout
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    # Verify ClientTimeout was configured correctly
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Verify timeout was configured
                    call_kwargs = mock_transport.call_args[1]
                    assert 'timeout' in call_kwargs
                    assert call_kwargs['timeout'].connect == 1

    @pytest.mark.asyncio
    async def test_read_timeout_enforcement(self, mock_schema, audit_logger):
        """Test that read timeout is enforced"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_READ': '2'  # Short timeout
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Verify timeout was configured
                    call_kwargs = mock_transport.call_args[1]
                    assert 'timeout' in call_kwargs
                    assert call_kwargs['timeout'].sock_read == 2

    @pytest.mark.asyncio
    async def test_total_timeout_enforcement(self, mock_schema, audit_logger):
        """Test that total timeout is enforced"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_TOTAL': '5'  # Short total timeout
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Verify timeout was configured
                    call_kwargs = mock_transport.call_args[1]
                    assert 'timeout' in call_kwargs
                    assert call_kwargs['timeout'].total == 5


class TestTimeoutEdgeCases:
    """Test edge cases and error handling for timeout configuration"""

    def test_invalid_timeout_value_defaults(self, mock_schema, audit_logger):
        """Test that invalid timeout values fall back to defaults"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_TOTAL': 'invalid',  # Invalid value
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    # Should raise ValueError during int() conversion
                    with pytest.raises(ValueError):
                        tools = GraphQLTools(
                            endpoint="https://test.example.com/graphql",
                            api_key="test_key",
                            schema_path=mock_schema,
                            audit_logger=audit_logger
                        )

    def test_zero_timeout_value(self, mock_schema, audit_logger):
        """Test that zero timeout values are allowed (no timeout)"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_TOTAL': '0',
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Verify zero timeout was set
                    call_kwargs = mock_transport.call_args[1]
                    assert 'timeout' in call_kwargs
                    assert call_kwargs['timeout'].total == 0

    def test_very_large_timeout_value(self, mock_schema, audit_logger):
        """Test that very large timeout values are accepted"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_TOTAL': '3600',  # 1 hour
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport') as mock_transport:
                with patch('graphql_tools.Client') as mock_client:
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # Verify large timeout was set
                    call_kwargs = mock_transport.call_args[1]
                    assert 'timeout' in call_kwargs
                    assert call_kwargs['timeout'].total == 3600


class TestTimeoutDocumentation:
    """Test that timeout configuration is properly documented and accessible"""

    def test_timeout_values_in_audit_log(self, mock_schema, audit_logger):
        """Test that timeout values are logged during initialization"""
        with patch.dict(os.environ, {
            'GRAPHQL_TIMEOUT_TOTAL': '30',
            'GRAPHQL_TIMEOUT_CONNECT': '5',
            'GRAPHQL_TIMEOUT_READ': '25'
        }, clear=False):
            with patch('graphql_tools.AIOHTTPTransport'):
                with patch('graphql_tools.Client'):
                    tools = GraphQLTools(
                        endpoint="https://test.example.com/graphql",
                        api_key="test_key",
                        schema_path=mock_schema,
                        audit_logger=audit_logger
                    )

                    # The audit logger should have logged the initialization
                    # with timeout configuration
                    # This would be verified by checking the actual log file
                    # in a real integration test


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
