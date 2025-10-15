"""
Unit tests for Audit Logger module
Tests compliance logging, event tracking, and security logging
"""

import pytest
import json
import hashlib
from pathlib import Path
from datetime import datetime


class TestAuditLoggerInitialization:
    """Test AuditLogger initialization"""

    def test_initialization_success(self, audit_logger, temp_dir):
        """Test successful initialization"""
        assert audit_logger.session_id is not None
        assert audit_logger.log_dir.exists()
        assert audit_logger.console_output is False

    def test_initialization_with_custom_session(self, temp_dir):
        """Test initialization with custom session ID"""
        from audit_logger import AuditLogger

        custom_session = "custom-session-123"
        logger = AuditLogger(
            log_dir=str(temp_dir / "audit"),
            session_id=custom_session,
            console_output=False
        )

        assert logger.session_id == custom_session

    def test_log_directory_creation(self, temp_dir):
        """Test that log directory is created if it doesn't exist"""
        from audit_logger import AuditLogger

        log_dir = temp_dir / "new_audit_dir"
        assert not log_dir.exists()

        logger = AuditLogger(log_dir=str(log_dir), console_output=False)

        assert log_dir.exists()

    def test_log_file_creation(self, audit_logger):
        """Test that log file is created"""
        today = datetime.now().strftime('%Y%m%d')
        log_file = audit_logger.log_dir / f"audit_{today}.jsonl"

        # Log an event to trigger file creation
        audit_logger.log_event("test_event", {"detail": "test"})

        assert log_file.exists()


class TestQueryLogging:
    """Test query logging functionality"""

    def test_log_query_success(self, audit_logger):
        """Test logging a successful query"""
        query = "query { users { id firstName } }"
        variables = {"limit": 10}
        response_data = {"data": {"users": [{"id": 1, "firstName": "John"}]}}

        audit_logger.log_query(
            query=query,
            variables=variables,
            response_data=response_data,
            status="success",
            duration_ms=150.5,
            pii_mode=False,
            request_id="test-req-001"
        )

        # Read the log file
        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            log_entries = [json.loads(line) for line in f]

        assert len(log_entries) == 1
        entry = log_entries[0]

        assert entry["event_type"] == "graphql_query"
        assert entry["session_id"] == audit_logger.session_id
        assert entry["request_id"] == "test-req-001"
        assert entry["status"] == "success"
        assert entry["duration_ms"] == 150.5
        assert entry["pii_mode"] is False
        assert "query_hash" in entry
        assert "query_preview" in entry
        assert "variables_hash" in entry
        assert "response_hash" in entry
        assert "response_size_bytes" in entry

    def test_log_query_variables_hashed(self, audit_logger):
        """Test that variables are hashed, not logged in plaintext"""
        query = "query { users { id } }"
        variables = {"userId": 12345, "email": "sensitive@example.com"}

        audit_logger.log_query(
            query=query,
            variables=variables,
            status="success"
        )

        # Read log entry
        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            log_line = f.readline()
            entry = json.loads(log_line)

        # Verify variables are hashed
        assert "variables_hash" in entry
        assert "variable_names" in entry
        assert entry["variable_names"] == ["userId", "email"]
        assert entry["variable_count"] == 2

        # Verify plaintext values are NOT in the log
        log_content = log_line
        assert "sensitive@example.com" not in log_content
        assert "12345" not in log_content

    def test_log_query_preview_limited(self, audit_logger):
        """Test that query preview is limited to 50 characters"""
        long_query = "query { " + ("a" * 100) + " }"

        audit_logger.log_query(query=long_query, status="success")

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert len(entry["query_preview"]) == 50

    def test_log_query_with_error(self, audit_logger):
        """Test logging a failed query"""
        query = "query { invalid }"

        audit_logger.log_query(
            query=query,
            status="error",
            error="Field 'invalid' not found",
            duration_ms=5.2
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["status"] == "error"
        assert entry["error"] == "Field 'invalid' not found"
        assert entry["duration_ms"] == 5.2

    def test_log_query_blocked(self, audit_logger):
        """Test logging a blocked query"""
        query = "mutation { deleteUser }"

        audit_logger.log_query(
            query=query,
            status="blocked",
            error="Mutations are not allowed",
            pii_mode=False
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["status"] == "blocked"
        assert "Mutations are not allowed" in entry["error"]

    def test_log_query_response_hashed(self, audit_logger):
        """Test that response data is hashed"""
        response_data = {
            "data": {
                "users": [
                    {"id": 1, "email": "user1@example.com"},
                    {"id": 2, "email": "user2@example.com"}
                ]
            }
        }

        audit_logger.log_query(
            query="query { users { id email } }",
            response_data=response_data,
            status="success"
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            log_line = f.readline()
            entry = json.loads(log_line)

        # Verify response is hashed
        assert "response_hash" in entry
        assert "response_size_bytes" in entry

        # Verify email addresses are NOT in the log
        assert "user1@example.com" not in log_line
        assert "user2@example.com" not in log_line


class TestEventLogging:
    """Test general event logging"""

    def test_log_event_info(self, audit_logger):
        """Test logging an info-level event"""
        audit_logger.log_event(
            event_type="server_start",
            details={"version": "1.0.0", "endpoint": "https://test.com"},
            level="info",
            request_id="req-123"
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["event_type"] == "server_start"
        assert entry["level"] == "info"
        assert entry["request_id"] == "req-123"
        assert entry["details"]["version"] == "1.0.0"

    def test_log_event_error(self, audit_logger):
        """Test logging an error-level event"""
        audit_logger.log_event(
            event_type="schema_load_failed",
            details={"error": "File not found"},
            level="error"
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["level"] == "error"
        assert entry["event_type"] == "schema_load_failed"

    def test_log_event_warning(self, audit_logger):
        """Test logging a warning-level event"""
        audit_logger.log_event(
            event_type="cache_miss",
            details={"query_name": "TENANT_INFO"},
            level="warning"
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["level"] == "warning"

    def test_multiple_events_separate_lines(self, audit_logger):
        """Test that multiple events are written to separate lines"""
        audit_logger.log_event("event_1", {"data": "first"})
        audit_logger.log_event("event_2", {"data": "second"})
        audit_logger.log_event("event_3", {"data": "third"})

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            lines = f.readlines()

        assert len(lines) == 3

        # Verify each line is valid JSON
        for line in lines:
            entry = json.loads(line)
            assert "event_type" in entry
            assert "timestamp" in entry


class TestSecurityEventLogging:
    """Test security event logging"""

    def test_log_security_event_mutation_blocked(self, audit_logger):
        """Test logging a blocked mutation"""
        query = "mutation { deleteUser(id: 123) }"

        audit_logger.log_security_event(
            event="mutation_blocked",
            reason="Mutations are not allowed (read-only mode)",
            query=query,
            severity="high",
            request_id="sec-req-001"
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["event_type"] == "security_event"
        assert entry["event"] == "mutation_blocked"
        assert entry["severity"] == "high"
        assert entry["request_id"] == "sec-req-001"
        assert "query_hash" in entry

    def test_log_security_event_pii_blocked(self, audit_logger):
        """Test logging blocked PII access"""
        query = "query { users { email phoneNumber } }"

        audit_logger.log_security_event(
            event="pii_field_blocked",
            reason="Query contains blocked PII fields: email, phoneNumber",
            query=query,
            severity="high"
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["event"] == "pii_field_blocked"
        assert "PII fields" in entry["reason"]

    def test_log_security_event_rate_limit(self, audit_logger):
        """Test logging rate limit exceeded"""
        audit_logger.log_security_event(
            event="rate_limit_exceeded",
            reason="Rate limit exceeded: 100 queries per 60 seconds",
            severity="medium"
        )

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["event"] == "rate_limit_exceeded"
        assert entry["severity"] == "medium"


class TestLogFileFormat:
    """Test log file format and structure"""

    def test_json_lines_format(self, audit_logger):
        """Test that logs are in JSON Lines format"""
        # Log multiple entries
        for i in range(5):
            audit_logger.log_event(f"event_{i}", {"index": i})

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            lines = f.readlines()

        # Each line should be valid JSON
        for line in lines:
            entry = json.loads(line)
            assert isinstance(entry, dict)

    def test_timestamp_format(self, audit_logger):
        """Test that timestamps are in ISO 8601 format with UTC"""
        audit_logger.log_event("test_event", {})

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        timestamp = entry["timestamp"]
        assert timestamp.endswith("Z")  # UTC timezone

        # Should be parseable as ISO 8601
        datetime.fromisoformat(timestamp.replace('Z', '+00:00'))

    def test_session_id_consistency(self, audit_logger):
        """Test that session ID is consistent across log entries"""
        audit_logger.log_event("event_1", {})
        audit_logger.log_event("event_2", {})
        audit_logger.log_event("event_3", {})

        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entries = [json.loads(line) for line in f]

        session_ids = [entry["session_id"] for entry in entries]
        assert len(set(session_ids)) == 1  # All same session ID
        assert session_ids[0] == audit_logger.session_id


class TestHashingUtility:
    """Test the internal hashing utility"""

    def test_hash_data_consistency(self, audit_logger):
        """Test that hashing is consistent for same data"""
        data = {"key": "value", "number": 123}

        hash1 = audit_logger._hash_data(data)
        hash2 = audit_logger._hash_data(data)

        assert hash1 == hash2

    def test_hash_data_different_for_different_data(self, audit_logger):
        """Test that different data produces different hashes"""
        data1 = {"key": "value1"}
        data2 = {"key": "value2"}

        hash1 = audit_logger._hash_data(data1)
        hash2 = audit_logger._hash_data(data2)

        assert hash1 != hash2

    def test_hash_data_order_independent(self, audit_logger):
        """Test that dict key order doesn't affect hash"""
        data1 = {"a": 1, "b": 2, "c": 3}
        data2 = {"c": 3, "a": 1, "b": 2}

        hash1 = audit_logger._hash_data(data1)
        hash2 = audit_logger._hash_data(data2)

        assert hash1 == hash2  # Same hash despite different order

    def test_hash_data_sha256(self, audit_logger):
        """Test that SHA-256 is used for hashing"""
        data = {"test": "data"}
        hash_result = audit_logger._hash_data(data)

        # SHA-256 produces 64 character hex string
        assert len(hash_result) == 64
        assert all(c in '0123456789abcdef' for c in hash_result)


class TestLogFlushing:
    """Test that logs are flushed immediately"""

    def test_logs_written_immediately(self, audit_logger):
        """Test that logs are written to disk immediately"""
        log_file = audit_logger.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"

        # Log an event
        audit_logger.log_event("immediate_test", {"data": "test"})

        # File should exist and contain the log entry immediately
        assert log_file.exists()

        with open(log_file, 'r') as f:
            content = f.read()
            assert "immediate_test" in content
