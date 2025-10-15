"""Centralized logging configuration for MCP server.

This module provides:
- Structured JSON logging for production
- Human-readable text logging for development
- Request correlation IDs
- Consistent formatting across all modules
- Configurable log levels and formats

Usage:
    from logging_config import configure_logging
    import logging

    configure_logging(level="INFO", json_format=False)
    logger = logging.getLogger(__name__)
    logger.info("Application started")
"""

import logging
import sys
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import uuid
import threading


# Thread-local storage for correlation IDs
_thread_local = threading.local()


def get_correlation_id() -> Optional[str]:
    """Get the correlation ID for the current request/operation.

    Returns:
        Correlation ID or None if not set.
    """
    return getattr(_thread_local, 'correlation_id', None)


def set_correlation_id(correlation_id: Optional[str] = None) -> str:
    """Set a correlation ID for the current request/operation.

    Args:
        correlation_id: Optional correlation ID to set. If None, generates a new UUID.

    Returns:
        The correlation ID that was set.
    """
    if correlation_id is None:
        correlation_id = str(uuid.uuid4())
    _thread_local.correlation_id = correlation_id
    return correlation_id


def clear_correlation_id() -> None:
    """Clear the correlation ID for the current request/operation."""
    if hasattr(_thread_local, 'correlation_id'):
        delattr(_thread_local, 'correlation_id')


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging.

    Produces JSON log entries with standardized fields:
    - timestamp: ISO 8601 UTC timestamp
    - level: Log level name (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    - logger: Logger name (typically module name)
    - message: Log message
    - module: Source module name
    - function: Source function name
    - line: Source line number
    - correlation_id: Request correlation ID (if set)
    - session_id: Session ID (if present in record)
    - exception: Exception traceback (if present)
    """

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON.

        Args:
            record: Log record to format.

        Returns:
            JSON-formatted log entry.
        """
        log_data: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }

        # Add correlation ID if available
        correlation_id = get_correlation_id()
        if correlation_id:
            log_data["correlation_id"] = correlation_id

        # Add extra fields from record
        if hasattr(record, 'session_id'):
            log_data["session_id"] = record.session_id

        if hasattr(record, 'request_id'):
            log_data["request_id"] = record.request_id

        if hasattr(record, 'user_id'):
            log_data["user_id"] = record.user_id

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add stack info if present (Python 3.2+)
        if hasattr(record, 'stack_info') and record.stack_info:
            log_data["stack_info"] = self.formatStack(record.stack_info)

        return json.dumps(log_data)


class ColoredFormatter(logging.Formatter):
    """Colored text formatter for terminal output.

    Uses ANSI color codes to make log levels visually distinct:
    - DEBUG: Cyan
    - INFO: Green
    - WARNING: Yellow
    - ERROR: Red
    - CRITICAL: Bold Red
    """

    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[1;31m', # Bold Red
        'RESET': '\033[0m'        # Reset
    }

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors.

        Args:
            record: Log record to format.

        Returns:
            Colored log entry.
        """
        # Add correlation ID to message if available
        correlation_id = get_correlation_id()
        if correlation_id:
            record.correlation_id = f"[{correlation_id[:8]}]"
        else:
            record.correlation_id = ""

        # Get color for log level
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']

        # Format the message
        record.levelname = f"{color}{record.levelname}{reset}"

        return super().format(record)


def configure_logging(
    level: str = "INFO",
    json_format: bool = False,
    enable_colors: bool = True,
    enable_correlation: bool = True
) -> None:
    """Configure application logging.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        json_format: Use JSON formatting for structured logs (default: False).
        enable_colors: Use colored output for text format (default: True).
        enable_correlation: Enable correlation ID tracking (default: True).

    Example:
        # Development - colored text output
        configure_logging(level="DEBUG", json_format=False, enable_colors=True)

        # Production - structured JSON output
        configure_logging(level="INFO", json_format=True, enable_colors=False)
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers.clear()

    # Console handler (stderr for proper stream separation)
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(log_level)

    if json_format:
        # Structured JSON logging for production
        console_handler.setFormatter(JSONFormatter())
    else:
        # Human-readable text logging for development
        if enable_colors and sys.stderr.isatty():
            # Use colored formatter for terminal output
            console_handler.setFormatter(
                ColoredFormatter(
                    '[%(asctime)s] %(levelname)s %(correlation_id)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )
            )
        else:
            # Plain text formatter
            console_handler.setFormatter(
                logging.Formatter(
                    '[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )
            )

    root_logger.addHandler(console_handler)

    # Log configuration
    logger = logging.getLogger(__name__)
    logger.info(
        f"Logging configured: level={level}, format={'json' if json_format else 'text'}, "
        f"correlation={'enabled' if enable_correlation else 'disabled'}"
    )


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance for a module.

    Args:
        name: Logger name (typically __name__).

    Returns:
        Logger instance.

    Example:
        logger = get_logger(__name__)
        logger.info("Operation completed")
    """
    return logging.getLogger(name)


# Logging best practices documentation
__doc__ += """

## Logging Best Practices

### Log Levels

- **DEBUG**: Detailed diagnostic information for debugging
  - Use for variable values, function parameters, loop iterations
  - Not visible in production (INFO level)

- **INFO**: General informational messages
  - Use for normal operation events (startup, shutdown, major operations)
  - Should tell a story about what the application is doing

- **WARNING**: Warning messages for recoverable issues
  - Use for degraded functionality, deprecated features, or unusual situations
  - Application continues to work but user should be aware

- **ERROR**: Error messages for operation failures
  - Use when an operation fails but application can continue
  - Always include exception details with exc_info=True

- **CRITICAL**: Critical errors that may cause shutdown
  - Use for fatal errors that prevent application from functioning
  - Typically followed by sys.exit() or similar

### Usage Patterns

```python
# Standard pattern for all modules
import logging

logger = logging.getLogger(__name__)

# Basic logging
logger.debug("Detailed trace information")
logger.info("Normal operation")
logger.warning("Unexpected but recoverable situation")
logger.error("Operation failed", exc_info=True)
logger.critical("Fatal error - shutting down")

# Structured logging with extra fields
logger.info("User logged in", extra={"user_id": 123, "session_id": "abc"})

# Correlation IDs for request tracking
from logging_config import set_correlation_id, clear_correlation_id

correlation_id = set_correlation_id()  # Generate new ID
try:
    logger.info("Processing request")
    # ... operation ...
finally:
    clear_correlation_id()
```

### What NOT to Log

- Passwords, API keys, tokens, or other secrets
- Personally Identifiable Information (PII) unless absolutely necessary
- Credit card numbers, SSNs, or other sensitive data
- Full request/response bodies (use hashes or summaries)

### Performance Considerations

```python
# GOOD - Lazy evaluation
logger.debug("Processing %d items", len(items))

# BAD - Always evaluated even if DEBUG is disabled
logger.debug(f"Processing {len(items)} items")
```
"""
