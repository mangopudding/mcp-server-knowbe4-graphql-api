"""Audit Logger for MCP Server for KnowBe4 GraphQL API.

Provides compliance-ready JSON logging with no emojis.
"""

import json
import logging
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any
import uuid


class AuditLogger:
    """Security-focused audit logger for GraphQL queries.

    Complies with SOC 2 and ISO 27001 requirements.
    """

    def __init__(
        self,
        log_dir: str = "logs/audit",
        session_id: Optional[str] = None,
        console_output: bool = True,
        project_root: Optional[Path] = None
    ):
        """Initialize audit logger.

        Args:
            log_dir: Directory for log files (relative or absolute).
            session_id: Unique session identifier (generated if not provided).
            console_output: Whether to also output to console.
            project_root: Project root directory (for relative paths, defaults to parent of mcp-server/).
        """
        # Determine the base directory for relative paths
        log_path = Path(log_dir)
        if not log_path.is_absolute():
            if project_root:
                # Use provided project root
                log_path = project_root / log_dir
            else:
                # Default: Use parent directory of this file (mcp-server/ -> PROJECT-MCP-KnowBe4/)
                log_path = Path(__file__).parent.parent / log_dir

        self.log_dir = log_path
        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            # If we can't create in the specified location, fall back to temp
            import tempfile
            self.log_dir = Path(tempfile.gettempdir()) / "knowbe4-mcp-logs"
            self.log_dir.mkdir(parents=True, exist_ok=True)

        self.session_id = session_id or str(uuid.uuid4())
        self.console_output = console_output

        # Setup file handler
        log_file = self.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"

        self.logger = logging.getLogger(f"audit.{self.session_id}")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False  # Don't propagate to root logger
        self.logger.handlers.clear()

        # JSON file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter('%(message)s'))
        self.logger.addHandler(file_handler)

        # Console handler (optional)
        if console_output:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(logging.Formatter('%(message)s'))
            self.logger.addHandler(console_handler)

    def _hash_data(self, data: Any) -> str:
        """Create SHA-256 hash of data for audit trail.

        Args:
            data: Data to hash.

        Returns:
            Hex string of hash.
        """
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()

    def log_query(
        self,
        query: str,
        variables: Optional[Dict[str, Any]] = None,
        response_data: Optional[Any] = None,
        status: str = "success",
        duration_ms: Optional[float] = None,
        pii_mode: bool = False,
        error: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> None:
        """Log a GraphQL query execution.

        Args:
            query: GraphQL query string.
            variables: Query variables.
            response_data: Response data (will be hashed).
            status: Execution status (success, error, blocked).
            duration_ms: Execution duration in milliseconds.
            pii_mode: Whether PII fields were included.
            error: Error message if applicable.
            request_id: Optional request ID for correlation (SECURITY FIX: L1).
        """
        log_entry: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            "session_id": self.session_id,
            "request_id": request_id,
            "event_type": "graphql_query",
            "query_hash": self._hash_data(query),
            "query_preview": query[:50] if query else None,  # Reduced from 200 to 50 chars
            "status": status,
            "pii_mode": pii_mode,
            "duration_ms": duration_ms,
        }

        # Hash variables instead of logging in plaintext (SECURITY FIX: H1)
        if variables:
            log_entry["variables_hash"] = self._hash_data(variables)
            log_entry["variable_names"] = list(variables.keys())
            log_entry["variable_count"] = len(variables)
        else:
            log_entry["variables_hash"] = None
            log_entry["variable_count"] = 0

        if response_data:
            log_entry["response_hash"] = self._hash_data(response_data)
            log_entry["response_size_bytes"] = len(json.dumps(response_data))

        if error:
            log_entry["error"] = error

        self.logger.info(json.dumps(log_entry))
        # Force immediate write to disk
        for handler in self.logger.handlers:
            handler.flush()

    def log_event(
        self,
        event_type: str,
        details: Dict[str, Any],
        level: str = "info",
        request_id: Optional[str] = None
    ) -> None:
        """Log a general event.

        Args:
            event_type: Type of event (e.g., 'server_start', 'config_load').
            details: Event details.
            level: Log level (info, warning, error).
            request_id: Optional request ID for correlation (SECURITY FIX: L1).
        """
        log_entry = {
            "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            "session_id": self.session_id,
            "request_id": request_id,
            "event_type": event_type,
            "level": level,
            "details": details
        }

        if level == "error":
            self.logger.error(json.dumps(log_entry))
        elif level == "warning":
            self.logger.warning(json.dumps(log_entry))
        else:
            self.logger.info(json.dumps(log_entry))
        # Force immediate write to disk
        for handler in self.logger.handlers:
            handler.flush()

    def log_security_event(
        self,
        event: str,
        reason: str,
        query: Optional[str] = None,
        severity: str = "high",
        request_id: Optional[str] = None
    ) -> None:
        """Log a security-related event.

        Args:
            event: Event description (e.g., 'mutation_blocked', 'pii_access_denied').
            reason: Reason for security action.
            query: Related query if applicable.
            severity: Severity level (low, medium, high, critical).
            request_id: Optional request ID for correlation (SECURITY FIX: L1).
        """
        log_entry = {
            "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            "session_id": self.session_id,
            "request_id": request_id,
            "event_type": "security_event",
            "event": event,
            "reason": reason,
            "severity": severity,
            "query_hash": self._hash_data(query) if query else None
        }

        self.logger.warning(json.dumps(log_entry))
        # Force immediate write to disk
        for handler in self.logger.handlers:
            handler.flush()
