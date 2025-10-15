"""
Unit tests for logging_config module (M4)

Tests standardized logging configuration including:
- JSON and text formatters
- Colored output
- Correlation ID tracking
- Configuration options
"""

import logging
import json
import sys
from io import StringIO
import pytest

# Import the module under test
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../mcp-server'))

from logging_config import (
    configure_logging,
    get_logger,
    JSONFormatter,
    ColoredFormatter,
    get_correlation_id,
    set_correlation_id,
    clear_correlation_id
)


class TestJSONFormatter:
    """Test JSONFormatter for structured logging"""

    def test_json_formatter_basic_log(self):
        """Test basic JSON log formatting"""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )

        output = formatter.format(record)
        data = json.loads(output)

        assert data["level"] == "INFO"
        assert data["logger"] == "test_logger"
        assert data["message"] == "Test message"
        assert data["module"] == "test"
        # function is None when LogRecord is created programmatically
        assert data["function"] is None or data["function"] == "<module>"
        assert data["line"] == 42
        assert "timestamp" in data
        assert data["timestamp"].endswith("Z")  # UTC timestamp

    def test_json_formatter_with_correlation_id(self):
        """Test JSON formatter includes correlation ID"""
        formatter = JSONFormatter()

        # Set correlation ID
        correlation_id = set_correlation_id("test-correlation-123")

        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )

        output = formatter.format(record)
        data = json.loads(output)

        assert data["correlation_id"] == "test-correlation-123"

        # Cleanup
        clear_correlation_id()

    def test_json_formatter_with_extra_fields(self):
        """Test JSON formatter includes extra fields from record"""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )

        # Add extra fields
        record.session_id = "session-456"
        record.request_id = "request-789"
        record.user_id = "user-123"

        output = formatter.format(record)
        data = json.loads(output)

        assert data["session_id"] == "session-456"
        assert data["request_id"] == "request-789"
        assert data["user_id"] == "user-123"

    def test_json_formatter_with_exception(self):
        """Test JSON formatter includes exception traceback"""
        formatter = JSONFormatter()

        try:
            raise ValueError("Test exception")
        except ValueError:
            record = logging.LogRecord(
                name="test_logger",
                level=logging.ERROR,
                pathname="test.py",
                lineno=42,
                msg="Error occurred",
                args=(),
                exc_info=sys.exc_info()
            )

        output = formatter.format(record)
        data = json.loads(output)

        assert data["message"] == "Error occurred"
        assert "exception" in data
        assert "ValueError: Test exception" in data["exception"]
        assert "Traceback" in data["exception"]


class TestColoredFormatter:
    """Test ColoredFormatter for terminal output"""

    def test_colored_formatter_basic_log(self):
        """Test colored formatter adds color codes"""
        formatter = ColoredFormatter(
            '[%(asctime)s] %(levelname)s %(correlation_id)s [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )

        output = formatter.format(record)

        # Check for color codes
        assert '\033[' in output  # ANSI escape code
        assert 'INFO' in output
        assert 'Test message' in output

    def test_colored_formatter_with_correlation_id(self):
        """Test colored formatter includes correlation ID"""
        formatter = ColoredFormatter(
            '[%(asctime)s] %(levelname)s %(correlation_id)s [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # Set correlation ID
        correlation_id = set_correlation_id("test-123")

        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )

        output = formatter.format(record)

        # Should include first 8 chars of correlation ID in brackets
        assert "[test-123" in output

        # Cleanup
        clear_correlation_id()

    def test_colored_formatter_different_levels(self):
        """Test colored formatter uses different colors for log levels"""
        formatter = ColoredFormatter(
            '%(levelname)s %(message)s'
        )

        levels = [
            (logging.DEBUG, "DEBUG"),
            (logging.INFO, "INFO"),
            (logging.WARNING, "WARNING"),
            (logging.ERROR, "ERROR"),
            (logging.CRITICAL, "CRITICAL")
        ]

        for level, level_name in levels:
            record = logging.LogRecord(
                name="test_logger",
                level=level,
                pathname="test.py",
                lineno=42,
                msg="Test message",
                args=(),
                exc_info=None
            )

            output = formatter.format(record)
            assert '\033[' in output  # Has color code
            assert level_name in output


class TestCorrelationID:
    """Test correlation ID tracking"""

    def test_set_correlation_id_manual(self):
        """Test setting correlation ID manually"""
        correlation_id = set_correlation_id("manual-id-123")
        assert correlation_id == "manual-id-123"
        assert get_correlation_id() == "manual-id-123"
        clear_correlation_id()

    def test_set_correlation_id_auto_generate(self):
        """Test auto-generating correlation ID"""
        correlation_id = set_correlation_id()
        assert correlation_id is not None
        assert len(correlation_id) == 36  # UUID format
        assert get_correlation_id() == correlation_id
        clear_correlation_id()

    def test_get_correlation_id_none_when_not_set(self):
        """Test get_correlation_id returns None when not set"""
        clear_correlation_id()
        assert get_correlation_id() is None

    def test_correlation_id_isolation(self):
        """Test correlation ID is thread-local"""
        # This is a basic test - full thread-local testing would require threading
        correlation_id1 = set_correlation_id("id-1")
        assert get_correlation_id() == "id-1"

        clear_correlation_id()
        assert get_correlation_id() is None

        correlation_id2 = set_correlation_id("id-2")
        assert get_correlation_id() == "id-2"
        assert correlation_id2 != correlation_id1

        clear_correlation_id()


class TestConfigureLogging:
    """Test logging configuration function"""

    def teardown_method(self):
        """Clean up logging handlers after each test"""
        # Remove all handlers from root logger
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            handler.close()
            root_logger.removeHandler(handler)

    def test_configure_logging_default(self):
        """Test default logging configuration"""
        configure_logging()

        root_logger = logging.getLogger()
        assert root_logger.level == logging.INFO
        assert len(root_logger.handlers) > 0

    def test_configure_logging_debug_level(self):
        """Test configuring DEBUG log level"""
        configure_logging(level="DEBUG")

        root_logger = logging.getLogger()
        assert root_logger.level == logging.DEBUG

    def test_configure_logging_json_format(self):
        """Test configuring JSON format"""
        configure_logging(level="INFO", json_format=True)

        root_logger = logging.getLogger()
        handler = root_logger.handlers[0]
        assert isinstance(handler.formatter, JSONFormatter)

    def test_configure_logging_text_format(self):
        """Test configuring text format"""
        configure_logging(level="INFO", json_format=False)

        root_logger = logging.getLogger()
        handler = root_logger.handlers[0]
        # Check it's not JSONFormatter
        assert not isinstance(handler.formatter, JSONFormatter)

    def test_configure_logging_multiple_levels(self):
        """Test configuring different log levels"""
        levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

        for level_str in levels:
            # Clean up previous handlers
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

            configure_logging(level=level_str)

            expected_level = getattr(logging, level_str)
            assert root_logger.level == expected_level

    def test_configure_logging_handler_to_stderr(self):
        """Test logging handler outputs to stderr"""
        configure_logging()

        root_logger = logging.getLogger()
        handler = root_logger.handlers[0]
        assert isinstance(handler, logging.StreamHandler)
        assert handler.stream == sys.stderr


class TestGetLogger:
    """Test get_logger function"""

    def test_get_logger_returns_logger(self):
        """Test get_logger returns a Logger instance"""
        logger = get_logger("test_module")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_module"

    def test_get_logger_with_name_variable(self):
        """Test get_logger with __name__ pattern"""
        logger = get_logger(__name__)
        assert isinstance(logger, logging.Logger)
        assert logger.name == __name__


class TestLoggingIntegration:
    """Integration tests for logging configuration"""

    def teardown_method(self):
        """Clean up logging handlers after each test"""
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            handler.close()
            root_logger.removeHandler(handler)
        clear_correlation_id()

    def test_json_logging_end_to_end(self):
        """Test complete JSON logging workflow"""
        # Capture stderr output
        captured_output = StringIO()

        # Configure logging with JSON format
        configure_logging(level="INFO", json_format=True)

        # Replace handler with one that writes to our StringIO
        root_logger = logging.getLogger()
        root_logger.handlers[0].stream = captured_output

        # Set correlation ID
        correlation_id = set_correlation_id("test-correlation")

        # Get logger and log message
        logger = get_logger("test_integration")
        logger.info("Test integration message")

        # Get output
        output = captured_output.getvalue()
        data = json.loads(output.strip())

        assert data["level"] == "INFO"
        assert data["message"] == "Test integration message"
        assert data["correlation_id"] == "test-correlation"
        assert "timestamp" in data

    def test_text_logging_end_to_end(self):
        """Test complete text logging workflow"""
        # Capture stderr output
        captured_output = StringIO()

        # Configure logging with text format
        configure_logging(level="INFO", json_format=False, enable_colors=False)

        # Replace handler with one that writes to our StringIO
        root_logger = logging.getLogger()
        root_logger.handlers[0].stream = captured_output

        # Get logger and log message
        logger = get_logger("test_integration")
        logger.info("Test text message")

        # Get output
        output = captured_output.getvalue()

        assert "INFO" in output
        assert "Test text message" in output
        assert "test_integration" in output

    def test_multiple_log_calls_with_correlation(self):
        """Test multiple log calls maintain correlation ID"""
        # Capture stderr output
        captured_output = StringIO()

        # Configure logging with JSON format
        configure_logging(level="INFO", json_format=True)

        # Replace handler with one that writes to our StringIO
        root_logger = logging.getLogger()
        root_logger.handlers[0].stream = captured_output

        # Set correlation ID
        correlation_id = set_correlation_id("test-multi")

        # Get logger and log multiple messages
        logger = get_logger("test_multi")
        logger.info("Message 1")
        logger.info("Message 2")
        logger.warning("Message 3")

        # Get output lines
        output_lines = captured_output.getvalue().strip().split('\n')
        assert len(output_lines) == 3

        # Each line should have the same correlation ID
        for line in output_lines:
            data = json.loads(line)
            assert data["correlation_id"] == "test-multi"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
