"""
Unit tests for Conversation Logger module
Tests user interaction tracking and conversation flow logging
"""

import pytest
import json
from datetime import datetime
from pathlib import Path


class TestConversationLoggerInitialization:
    """Test ConversationLogger initialization"""

    def test_initialization_success(self, conversation_logger, temp_dir):
        """Test successful initialization"""
        assert conversation_logger.session_id == "test-session"
        assert conversation_logger.log_dir.exists()
        assert conversation_logger.active_context is None

    def test_initialization_with_default_session(self, temp_dir):
        """Test initialization without custom session ID"""
        from conversation_logger import ConversationLogger

        logger = ConversationLogger(log_dir=str(temp_dir / "conversation"))

        assert logger.session_id == "unknown"

    def test_log_directory_creation(self, temp_dir):
        """Test that log directory is created"""
        from conversation_logger import ConversationLogger

        log_dir = temp_dir / "new_conversation_dir"
        assert not log_dir.exists()

        logger = ConversationLogger(log_dir=str(log_dir))

        assert log_dir.exists()

    def test_log_file_creation(self, conversation_logger):
        """Test that log file is created on first write"""
        today = datetime.now().strftime('%Y%m%d')
        log_file = conversation_logger.log_dir / f"conversations_{today}.jsonl"

        # Start and complete a conversation
        conversation_logger.start_conversation("Test question")
        conversation_logger.complete_conversation({"result": "test"}, success=True)

        assert log_file.exists()


class TestConversationFlow:
    """Test conversation tracking flow"""

    def test_start_conversation(self, conversation_logger):
        """Test starting a new conversation"""
        conv_id = conversation_logger.start_conversation(
            user_question="What is the tenant info?",
            request_id="req-001"
        )

        assert conv_id is not None
        assert conversation_logger.active_context is not None
        assert conversation_logger.active_context.user_question == "What is the tenant info?"
        assert conversation_logger.active_context.request_id == "req-001"

    def test_start_conversation_with_custom_id(self, conversation_logger):
        """Test starting conversation with custom ID"""
        custom_id = "custom-conv-123"

        conv_id = conversation_logger.start_conversation(
            user_question="Test",
            conversation_id=custom_id
        )

        assert conv_id == custom_id
        assert conversation_logger.active_context.conversation_id == custom_id

    def test_log_tool_call(self, conversation_logger):
        """Test logging a tool call"""
        conversation_logger.start_conversation("Test question")

        conversation_logger.log_tool_call(
            tool_name="query_graphql",
            parameters={"query": "{ users { id } }", "variables": None},
            result={"data": {"users": []}},
            duration_ms=150.5,
            success=True
        )

        assert len(conversation_logger.active_context.processing_steps) == 2  # USER_QUESTION + TOOL_CALL

    def test_log_tool_call_parameters_hashed(self, conversation_logger):
        """Test that tool call parameters are hashed"""
        conversation_logger.start_conversation("Test")

        sensitive_params = {
            "query": "query { users { email } }",
            "variables": {"userId": 12345, "email": "sensitive@test.com"}
        }

        conversation_logger.log_tool_call(
            tool_name="query_graphql",
            parameters=sensitive_params,
            success=True
        )

        # Check the processing step
        tool_call_event = conversation_logger.active_context.processing_steps[-1]

        assert "parameters_hash" in tool_call_event.content
        assert "parameter_names" in tool_call_event.content
        assert "parameter_count" in tool_call_event.content

        # Verify sensitive data is NOT in the step
        event_str = str(tool_call_event.content)
        assert "sensitive@test.com" not in event_str
        assert "12345" not in event_str

    def test_log_processing_step(self, conversation_logger):
        """Test logging a processing step"""
        conversation_logger.start_conversation("Test")

        conversation_logger.log_processing_step(
            step_name="validate_query",
            details={"query_length": 50, "has_variables": True},
            duration_ms=5.2
        )

        steps = conversation_logger.active_context.processing_steps
        processing_step = [s for s in steps if s.content.get("step_name") == "validate_query"][0]

        assert processing_step is not None
        assert processing_step.duration_ms == 5.2
        assert processing_step.content["details"]["query_length"] == 50

    def test_complete_conversation_success(self, conversation_logger):
        """Test completing a successful conversation"""
        conversation_logger.start_conversation("Test question")

        conversation_logger.log_tool_call(
            tool_name="get_quick_query",
            parameters={"query_name": "TENANT_INFO"},
            result={"data": {"account": {"id": 1}}},
            success=True
        )

        response = {"success": True, "data": {"account": {"id": 1}}}

        conversation_logger.complete_conversation(response, success=True)

        # Verify log file was written
        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        assert log_file.exists()

        # Verify active context is reset
        assert conversation_logger.active_context is None

    def test_complete_conversation_with_error(self, conversation_logger):
        """Test completing a conversation with error"""
        conversation_logger.start_conversation("Test")

        response = {"success": False, "error": "Query validation failed"}

        conversation_logger.complete_conversation(
            response,
            success=False,
            error="Query validation failed"
        )

        # Verify log written
        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["success"] is False
        assert entry["error"] == "Query validation failed"

    def test_log_error_standalone(self, conversation_logger):
        """Test logging standalone error without active conversation"""
        conversation_logger.log_error(
            "Server initialization failed",
            {"component": "GraphQLTools"}
        )

        # Verify standalone error was logged
        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        assert log_file.exists()

        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["event_type"] == "standalone_error"
        assert "Server initialization failed" in entry["error"]

    def test_log_error_during_conversation(self, conversation_logger):
        """Test logging error during active conversation"""
        conversation_logger.start_conversation("Test")

        conversation_logger.log_error(
            "Query execution failed",
            {"query": "invalid query"}
        )

        # Error should be added to processing steps
        error_events = [
            s for s in conversation_logger.active_context.processing_steps
            if s.content.get("error")
        ]

        assert len(error_events) == 1
        assert conversation_logger.active_context.success is False


class TestFullResponseLogging:
    """Test full response storage in conversation logs"""

    def test_complete_response_stored(self, conversation_logger):
        """Test that complete response is stored"""
        conversation_logger.start_conversation("Test")

        full_response = {
            "success": True,
            "data": {
                "users": [
                    {"id": 1, "firstName": "John", "lastName": "Doe"},
                    {"id": 2, "firstName": "Jane", "lastName": "Smith"}
                ]
            }
        }

        conversation_logger.complete_conversation(full_response, success=True)

        # Read log file
        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        # Verify full response is stored
        assert "final_response" in entry
        assert "response_full" in entry["final_response"]
        assert entry["final_response"]["response_full"] == full_response

    def test_response_preview_limited(self, conversation_logger):
        """Test that response preview is limited to 500 chars"""
        conversation_logger.start_conversation("Test")

        large_response = {"data": "x" * 1000}

        conversation_logger.complete_conversation(large_response, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        preview = entry["final_response"]["response_preview"]
        assert len(preview) == 500

    def test_response_hashed(self, conversation_logger):
        """Test that response is also hashed"""
        conversation_logger.start_conversation("Test")

        response = {"data": "test data"}

        conversation_logger.complete_conversation(response, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert "response_hash" in entry["final_response"]
        assert len(entry["final_response"]["response_hash"]) == 64  # SHA-256


class TestConversationLogFormat:
    """Test conversation log format"""

    def test_json_lines_format(self, conversation_logger):
        """Test that conversations are logged in JSON Lines format"""
        # Log multiple conversations
        for i in range(3):
            conversation_logger.start_conversation(f"Question {i}")
            conversation_logger.complete_conversation({"result": i}, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            lines = f.readlines()

        assert len(lines) == 3

        # Each line should be valid JSON
        for line in lines:
            entry = json.loads(line)
            assert isinstance(entry, dict)
            assert "conversation_id" in entry

    def test_complete_log_structure(self, conversation_logger):
        """Test complete log entry structure"""
        conversation_logger.start_conversation("Test question", request_id="req-123")

        conversation_logger.log_processing_step("step1", {"info": "test"})
        conversation_logger.log_tool_call("test_tool", {"param": "value"}, success=True)

        conversation_logger.complete_conversation({"result": "success"}, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        # Verify all expected fields
        assert "conversation_id" in entry
        assert "session_id" in entry
        assert "request_id" in entry
        assert "started_at" in entry
        assert "completed_at" in entry
        assert "user_question" in entry
        assert "user_question_hash" in entry
        assert "processing_steps" in entry
        assert "final_response" in entry
        assert "total_duration_ms" in entry
        assert "success" in entry
        assert "step_count" in entry

    def test_timestamp_format(self, conversation_logger):
        """Test timestamp format is ISO 8601 with UTC"""
        conversation_logger.start_conversation("Test")
        conversation_logger.complete_conversation({"result": "test"}, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        started_at = entry["started_at"]
        completed_at = entry["completed_at"]

        assert started_at.endswith("Z")
        assert completed_at.endswith("Z")

        # Should be parseable
        datetime.fromisoformat(started_at.replace('Z', '+00:00'))
        datetime.fromisoformat(completed_at.replace('Z', '+00:00'))

    def test_duration_calculation(self, conversation_logger):
        """Test that duration is calculated correctly"""
        import time

        conversation_logger.start_conversation("Test")

        time.sleep(0.1)  # Sleep 100ms

        conversation_logger.complete_conversation({"result": "test"}, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        duration_ms = entry["total_duration_ms"]

        assert duration_ms >= 100  # At least 100ms
        assert duration_ms < 500  # But not too long


class TestProcessingSteps:
    """Test processing step tracking"""

    def test_multiple_processing_steps(self, conversation_logger):
        """Test tracking multiple processing steps"""
        conversation_logger.start_conversation("Complex query")

        conversation_logger.log_processing_step("validate_query", {"valid": True})
        conversation_logger.log_processing_step("check_cache", {"hit": False})
        conversation_logger.log_processing_step("execute_query", {"duration": 150})
        conversation_logger.log_processing_step("store_cache", {"stored": True})

        steps = conversation_logger.active_context.processing_steps

        # USER_QUESTION + 4 processing steps
        assert len(steps) >= 5

    def test_processing_step_timestamps(self, conversation_logger):
        """Test that each processing step has timestamp"""
        conversation_logger.start_conversation("Test")

        conversation_logger.log_processing_step("step1", {})
        conversation_logger.log_processing_step("step2", {})

        for step in conversation_logger.active_context.processing_steps:
            assert step.timestamp is not None
            assert step.timestamp.endswith("Z")

    def test_step_count_in_log(self, conversation_logger):
        """Test that step count is included in final log"""
        conversation_logger.start_conversation("Test")

        for i in range(5):
            conversation_logger.log_processing_step(f"step_{i}", {"index": i})

        conversation_logger.complete_conversation({"result": "test"}, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        # USER_QUESTION + 5 steps + RESPONSE = 7 steps
        assert entry["step_count"] >= 6


class TestHashingUtility:
    """Test internal hashing utility"""

    def test_hash_content_consistency(self, conversation_logger):
        """Test that hashing is consistent"""
        content = {"key": "value", "number": 123}

        hash1 = conversation_logger._hash_content(content)
        hash2 = conversation_logger._hash_content(content)

        assert hash1 == hash2

    def test_hash_content_sha256(self, conversation_logger):
        """Test that SHA-256 is used"""
        content = {"test": "data"}
        hash_result = conversation_logger._hash_content(content)

        assert len(hash_result) == 64
        assert all(c in '0123456789abcdef' for c in hash_result)

    def test_user_question_hashed(self, conversation_logger):
        """Test that user question is hashed in log"""
        question = "What is my organization's risk score?"

        conversation_logger.start_conversation(question)
        conversation_logger.complete_conversation({"result": "test"}, success=True)

        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert "user_question_hash" in entry
        assert entry["user_question"] == question  # Also stored in plaintext for analysis


class TestLogFlushing:
    """Test that logs are flushed immediately"""

    def test_logs_written_immediately(self, conversation_logger):
        """Test that logs are written to disk immediately"""
        log_file = conversation_logger.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"

        conversation_logger.start_conversation("Immediate test")
        conversation_logger.complete_conversation({"result": "test"}, success=True)

        # File should exist immediately
        assert log_file.exists()

        with open(log_file, 'r') as f:
            content = f.read()
            assert "Immediate test" in content
