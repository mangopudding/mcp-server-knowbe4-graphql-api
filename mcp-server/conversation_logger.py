"""Conversation Logger for MCP Server for KnowBe4 GraphQL API.

Logs user interactions, processing steps, and responses for improvement analysis.
"""

import json
import logging
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict, field
from enum import Enum


class ConversationEventType(Enum):
    """Types of conversation events."""

    USER_QUESTION = "user_question"
    TOOL_CALL = "tool_call"
    PROCESSING_STEP = "processing_step"
    RESPONSE = "response"
    ERROR = "error"


@dataclass
class ConversationEvent:
    """Single event in a conversation flow."""

    event_type: ConversationEventType
    timestamp: str
    content: Dict[str, Any]
    duration_ms: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationContext:
    """Full context of a conversation interaction."""

    conversation_id: str
    session_id: str
    request_id: Optional[str]
    started_at: str
    completed_at: Optional[str] = None
    user_question: Optional[str] = None
    processing_steps: List[ConversationEvent] = field(default_factory=list)
    final_response: Optional[Dict[str, Any]] = None
    total_duration_ms: Optional[float] = None
    success: bool = True
    error: Optional[str] = None


class ConversationLogger:
    """Enhanced logging for user conversations and tool interactions.

    Designed to capture the full flow for improvement analysis.

    IMPORTANT: This logger stores full responses (not just hashes) for analysis.
    Ensure logs are stored securely and have appropriate access controls.
    Consider data retention policies and privacy regulations (GDPR, etc.).
    """

    def __init__(
        self,
        log_dir: str = "logs/conversation",
        session_id: Optional[str] = None,
        project_root: Optional[Path] = None
    ):
        """Initialize conversation logger.

        Args:
            log_dir: Directory for conversation logs (relative or absolute).
            session_id: Unique session identifier.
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
        except OSError:
            # Fallback to temp directory
            import tempfile
            self.log_dir = Path(tempfile.gettempdir()) / "knowbe4-mcp-conversations"
            self.log_dir.mkdir(parents=True, exist_ok=True)

        self.session_id = session_id or "unknown"

        # Setup logging
        log_file = self.log_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.jsonl"

        self.logger = logging.getLogger(f"conversation.{self.session_id}")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False  # Don't propagate to root logger
        self.logger.handlers.clear()

        # JSON file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter('%(message)s'))
        self.logger.addHandler(file_handler)

        # Active conversation context
        self.active_context: Optional[ConversationContext] = None

    def _hash_content(self, content: Any) -> str:
        """Create SHA-256 hash of content for privacy."""
        content_str = json.dumps(content, sort_keys=True)
        return hashlib.sha256(content_str.encode()).hexdigest()

    def start_conversation(
        self,
        user_question: str,
        conversation_id: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> str:
        """Start tracking a new conversation.

        Args:
            user_question: The user's question or request.
            conversation_id: Optional conversation ID (generated if not provided).
            request_id: Optional request ID for correlation with audit logs (SECURITY FIX: L1).

        Returns:
            The conversation ID.
        """
        import uuid

        conversation_id = conversation_id or str(uuid.uuid4())

        self.active_context = ConversationContext(
            conversation_id=conversation_id,
            session_id=self.session_id,
            request_id=request_id,
            started_at=datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            user_question=user_question
        )

        # Log the start event
        event = ConversationEvent(
            event_type=ConversationEventType.USER_QUESTION,
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            content={
                "question": user_question,
                "question_hash": self._hash_content(user_question)
            }
        )

        if self.active_context:
            self.active_context.processing_steps.append(event)

        return conversation_id

    def log_tool_call(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        result: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[float] = None,
        success: bool = True,
        error: Optional[str] = None
    ) -> None:
        """Log an MCP tool call.

        Args:
            tool_name: Name of the tool called.
            parameters: Parameters passed to the tool.
            result: Tool execution result.
            duration_ms: Execution duration in milliseconds.
            success: Whether the call succeeded.
            error: Error message if failed.
        """
        if not self.active_context:
            return

        # Hash parameters instead of logging in plaintext (SECURITY FIX: H2)
        param_names = list(parameters.keys()) if isinstance(parameters, dict) else None
        param_count = len(parameters) if parameters else 0

        event = ConversationEvent(
            event_type=ConversationEventType.TOOL_CALL,
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            duration_ms=duration_ms,
            content={
                "tool_name": tool_name,
                "parameters_hash": self._hash_content(parameters),
                "parameter_names": param_names,
                "parameter_count": param_count,
                "success": success
            },
            metadata={
                "result_hash": self._hash_content(result) if result else None,
                "result_size_bytes": len(json.dumps(result)) if result else 0,
                "error": error
            }
        )

        self.active_context.processing_steps.append(event)

    def log_processing_step(
        self,
        step_name: str,
        details: Dict[str, Any],
        duration_ms: Optional[float] = None
    ) -> None:
        """Log a processing step.

        Args:
            step_name: Name of the processing step.
            details: Step details.
            duration_ms: Step duration in milliseconds.
        """
        if not self.active_context:
            return

        event = ConversationEvent(
            event_type=ConversationEventType.PROCESSING_STEP,
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            duration_ms=duration_ms,
            content={
                "step_name": step_name,
                "details": details
            }
        )

        self.active_context.processing_steps.append(event)

    def complete_conversation(
        self,
        response: Dict[str, Any],
        success: bool = True,
        error: Optional[str] = None
    ) -> None:
        """Complete and log the conversation.

        Args:
            response: Final response sent to user.
            success: Whether the conversation succeeded.
            error: Error message if failed.
        """
        if not self.active_context:
            return

        # Calculate total duration
        start_time = datetime.fromisoformat(self.active_context.started_at.replace('Z', '+00:00'))
        end_time = datetime.now(timezone.utc).replace(tzinfo=start_time.tzinfo)
        total_duration_ms = (end_time - start_time).total_seconds() * 1000

        # Update context
        self.active_context.completed_at = datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z"
        self.active_context.final_response = {
            "response_hash": self._hash_content(response),
            "response_size_bytes": len(json.dumps(response)),
            "response_preview": str(response)[:500] if response else None,
            "response_full": response  # Store complete response for analysis
        }
        self.active_context.total_duration_ms = total_duration_ms
        self.active_context.success = success
        self.active_context.error = error

        # Add final response event
        response_event = ConversationEvent(
            event_type=ConversationEventType.RESPONSE if success else ConversationEventType.ERROR,
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            content={
                "response_hash": self._hash_content(response),
                "response_size_bytes": len(json.dumps(response)),
                "response_full": response,  # Include full response in event
                "success": success,
                "error": error
            }
        )
        self.active_context.processing_steps.append(response_event)

        # Log the complete conversation
        conversation_log = self._serialize_context(self.active_context)
        self.logger.info(json.dumps(conversation_log))
        # Force immediate write to disk
        for handler in self.logger.handlers:
            handler.flush()

        # Reset active context
        self.active_context = None

    def _serialize_context(self, context: ConversationContext) -> Dict[str, Any]:
        """Serialize conversation context to JSON-compatible dict.

        Args:
            context: Conversation context to serialize.

        Returns:
            JSON-compatible dictionary.
        """
        return {
            "conversation_id": context.conversation_id,
            "session_id": context.session_id,
            "request_id": context.request_id,
            "started_at": context.started_at,
            "completed_at": context.completed_at,
            "user_question": context.user_question,
            "user_question_hash": self._hash_content(context.user_question) if context.user_question else None,
            "processing_steps": [
                {
                    "event_type": event.event_type.value,
                    "timestamp": event.timestamp,
                    "content": event.content,
                    "duration_ms": event.duration_ms,
                    "metadata": event.metadata
                }
                for event in context.processing_steps
            ],
            "final_response": context.final_response,
            "total_duration_ms": context.total_duration_ms,
            "success": context.success,
            "error": context.error,
            "step_count": len(context.processing_steps)
        }

    def log_error(self, error_message: str, error_details: Optional[Dict[str, Any]] = None) -> None:
        """Log an error during conversation.

        Args:
            error_message: Error message.
            error_details: Additional error details.
        """
        if not self.active_context:
            # Log standalone error
            error_log = {
                "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
                "session_id": self.session_id,
                "event_type": "standalone_error",
                "error": error_message,
                "details": error_details
            }
            self.logger.error(json.dumps(error_log))
            # Force immediate write to disk
            for handler in self.logger.handlers:
                handler.flush()
            return

        # Add error event to active conversation
        error_event = ConversationEvent(
            event_type=ConversationEventType.ERROR,
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
            content={
                "error": error_message,
                "details": error_details or {}
            }
        )

        self.active_context.processing_steps.append(error_event)
        self.active_context.success = False
        self.active_context.error = error_message
