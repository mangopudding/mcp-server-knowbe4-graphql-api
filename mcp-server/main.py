#!/usr/bin/env python3
"""MCP Server for KnowBe4 GraphQL API.

Secure, read-only access to KnowBe4 GraphQL API via Model Context Protocol.
"""

import os
import sys
import json
import logging
import asyncio
from functools import wraps
from pathlib import Path
from typing import Optional, Dict, Any, Callable
from dotenv import load_dotenv
from fastmcp import FastMCP
from audit_logger import AuditLogger
from conversation_logger import ConversationLogger
from graphql_tools import GraphQLTools, GraphQLQueryError
from query_library import QueryLibrary  # Legacy - kept for backwards compatibility
from queries import QueryCache  # Week 2 refactoring - moved to queries module
from queries.query_registry import QueryRegistry, get_registry  # Week 2 refactoring - centralized registry
from patterns import PatternMatcher
from topics import TopicResolver

# Week 3 refactoring - formatting and helper utilities
from formatters import enhance_error_message, format_smart_summary, format_result_for_question
from helpers import ConversationContext, UserPreferences
from helpers.nlp_helpers import extract_variables_from_question
from helpers.dashboard_helpers import detect_and_execute_dashboard, generate_follow_up_suggestions


# Custom exception hierarchy for better error handling (H2)
class MCPServerError(Exception):
    """Base exception for MCP server errors."""

    pass


class QueryExecutionError(MCPServerError):
    """Error during query execution."""

    pass


class ContextExtractionError(MCPServerError):
    """Error during context extraction."""

    pass


# Retry decorator for transient failures (H2)
def with_retry(max_attempts: int = 3, backoff_factor: float = 2.0) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Retry function execution with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts.
        backoff_factor: Multiplier for backoff delay.
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception: Optional[Exception] = None

            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except GraphQLQueryError as e:
                    # Don't retry validation errors
                    raise
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        delay = (backoff_factor ** attempt)
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt + 1}/{max_attempts}), "
                            f"retrying in {delay}s: {e}"
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            f"{func.__name__} failed after {max_attempts} attempts: {e}",
                            exc_info=True
                        )

            # last_exception will never be None at this point
            assert last_exception is not None
            raise last_exception

        return wrapper
    return decorator


# Import logging configuration
from logging_config import configure_logging, get_logger

# Configure logging from environment variables
log_level = os.getenv("LOG_LEVEL", "INFO")
json_logs = os.getenv("LOG_FORMAT", "text").lower() == "json"
enable_colors = os.getenv("LOG_ENABLE_COLORS", "true").lower() == "true"
enable_correlation = os.getenv("LOG_CORRELATION_ENABLED", "true").lower() == "true"

# Setup centralized logging configuration
configure_logging(
    level=log_level,
    json_format=json_logs,
    enable_colors=enable_colors,
    enable_correlation=enable_correlation
)

# Get logger for this module
logger = get_logger(__name__)

# Load environment variables
logger.info("Loading environment variables...")
load_dotenv()

# Initialize MCP server
logger.info("Initializing FastMCP server...")
mcp = FastMCP("MCP Server for KnowBe4 GraphQL API")

# NOTE: ConversationContext and UserPreferences classes moved to helpers/ (Week 3 refactoring)
# Previously defined inline at lines 42-232 (190 lines)
# Now imported from helpers module for better code organization


# Global state
audit_logger: Optional[AuditLogger] = None
conversation_logger: Optional[ConversationLogger] = None
graphql_tools: Optional[GraphQLTools] = None
pii_mode_configured: bool = False
query_cache = QueryCache(default_ttl=300)  # 5 minute cache
conversation_context = ConversationContext()  # Track conversation state
user_preferences = UserPreferences()  # Track user preferences (Phase 4.2)

# Pattern matching and topic resolution (Week 1 refactoring)
pattern_matcher: Optional[PatternMatcher] = None
topic_resolver: Optional[TopicResolver] = None


# Error handling utility functions (H2)
async def execute_query_with_timeout(
    query: str,
    variables: Optional[Dict[str, Any]] = None,
    timeout_seconds: int = 30,
    request_id: Optional[str] = None
) -> Dict[str, Any]:
    """Execute query with timeout protection.

    Args:
        query: GraphQL query.
        variables: Query variables.
        timeout_seconds: Maximum execution time.
        request_id: Optional request ID for logging.

    Returns:
        Query result.

    Raises:
        asyncio.TimeoutError: If query exceeds timeout.
        QueryExecutionError: If query fails.
    """
    # Ensure graphql_tools is initialized
    assert graphql_tools is not None, "GraphQL tools not initialized"

    try:
        result = await asyncio.wait_for(
            graphql_tools.execute_query(query, variables, request_id=request_id),
            timeout=timeout_seconds
        )
        return result
    except asyncio.TimeoutError:
        error_msg = f"Query execution exceeded {timeout_seconds}s timeout"
        logger.error(error_msg, extra={"query": query[:200]})
        raise QueryExecutionError(error_msg)
    except Exception as e:
        error_msg = f"Query execution failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise QueryExecutionError(error_msg) from e


async def safe_context_extraction(
    query_name: str,
    result: Dict[str, Any]
) -> bool:
    """Safely extract context with error handling.

    Args:
        query_name: Name of the query being executed.
        result: Query result data.

    Returns:
        True if extraction succeeded, False otherwise.
    """
    try:
        conversation_context.extract_context(query_name, {"data": result})
        logger.debug(f"Context extracted from {query_name}")
        return True
    except Exception as e:
        logger.warning(
            f"Failed to extract context from {query_name}: {e}",
            exc_info=True
        )
        # Don't propagate - context extraction is best-effort
        return False


async def warm_cache_on_startup():
    """Pre-execute common queries to warm cache for faster first responses."""
    if not graphql_tools:
        logger.warning("Cannot warm cache - GraphQL tools not initialized")
        return

    common_queries = [
        "TENANT_INFO",
        "ORGANIZATION_RISK_SCORE",
        "ACTIVE_TRAINING_CAMPAIGNS",
        "HIGH_RISK_USERS",
        "ALL_GROUPS"
    ]

    logger.info(f"Cache warming: Starting with {len(common_queries)} common queries...")
    warmed_count = 0

    for query_name in common_queries:
        try:
            # Execute query and cache result
            query = QueryLibrary.get_query(query_name)
            if query:
                result = await graphql_tools.execute_query(query, None)
                cache_key = f"{query_name}:None"
                query_cache.set(cache_key, result)
                warmed_count += 1
                logger.info(f"Cache warmed: {query_name}")
            else:
                logger.warning(f"Cache warming: Query {query_name} not found")
        except Exception as e:
            logger.warning(f"Cache warming failed for {query_name}: {e}")

    logger.info(f"Cache warming complete: {warmed_count}/{len(common_queries)} queries cached")

    # Log the event
    if audit_logger:
        audit_logger.log_event(
            "cache_warmed",
            {
                "queries_cached": warmed_count,
                "total_queries": len(common_queries),
                "queries": common_queries[:warmed_count]
            }
        )


def initialize_server() -> None:
    """Initialize server components with environment configuration."""
    global audit_logger, conversation_logger, graphql_tools, pattern_matcher, topic_resolver

    logger.info("=== Server Initialization Started ===")

    # Get environment variables
    endpoint = os.getenv("GRAPHQL_ENDPOINT")
    api_key = os.getenv("GRAPHQL_API_KEY")
    schema_path = os.getenv("GRAPHQL_SCHEMA_PATH", "config/schema.json")
    log_dir = os.getenv("AUDIT_LOG_DIR", "logs/audit")
    pii_mode = os.getenv("PII_MODE", "false").lower() == "true"
    verbose_errors = os.getenv("VERBOSE_ERRORS", "true").lower() == "true"
    cache_warming = os.getenv("CACHE_WARMING", "true").lower() == "true"

    # Logger disable flags
    disable_audit = os.getenv("DISABLE_AUDIT_LOG", "false").lower() == "true"
    disable_conversation = os.getenv("DISABLE_CONVERSATION_LOG", "true").lower() == "true"

    logger.info(f"Config: endpoint={endpoint}")
    logger.info(f"Config: schema_path={schema_path}")
    logger.info(f"Config: log_dir={log_dir}")
    logger.info(f"Config: pii_mode={pii_mode}")
    logger.info(f"Config: verbose_errors={verbose_errors}")
    logger.info(f"Config: cache_warming={'ENABLED' if cache_warming else 'DISABLED'}")
    logger.info(f"Config: audit_logging={'DISABLED' if disable_audit else 'ENABLED'}")
    logger.info(f"Config: conversation_logging={'DISABLED' if disable_conversation else 'ENABLED'}")

    # Validate required configuration
    if not endpoint:
        logger.error("GRAPHQL_ENDPOINT environment variable is required")
        sys.exit(1)

    if not api_key:
        logger.error("GRAPHQL_API_KEY environment variable is required")
        sys.exit(1)

    # Initialize audit logger
    if not disable_audit:
        logger.info("Initializing AuditLogger...")
        try:
            audit_logger = AuditLogger(log_dir=log_dir, console_output=False)
            logger.info("AuditLogger initialized successfully")
            audit_logger.log_event(
                "server_start",
                {
                    "endpoint": endpoint,
                    "schema_path": schema_path,
                    "pii_mode": pii_mode
                }
            )
        except Exception as e:
            logger.error(f"Failed to initialize AuditLogger: {e}", exc_info=True)
            sys.exit(1)
    else:
        logger.warning("AuditLogger DISABLED - compliance logging will not be recorded")
        audit_logger = None

    # Initialize conversation logger
    if not disable_conversation:
        logger.info("Initializing ConversationLogger...")
        try:
            conversation_logger = ConversationLogger(
                log_dir=os.getenv("CONVERSATION_LOG_DIR", "logs/conversation"),
                session_id=audit_logger.session_id if audit_logger else None
            )
            logger.info("ConversationLogger initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize ConversationLogger: {e}", exc_info=True)
            sys.exit(1)
    else:
        logger.info("ConversationLogger DISABLED - user interaction logging will not be recorded")
        conversation_logger = None

    # Initialize GraphQL tools
    logger.info("Initializing GraphQLTools...")
    try:
        graphql_tools = GraphQLTools(
            endpoint=endpoint,
            api_key=api_key,
            schema_path=schema_path,
            audit_logger=audit_logger,
            pii_mode=pii_mode,
            verbose_errors=verbose_errors
        )
        logger.info("GraphQLTools initialized successfully")

        # Initialize pattern matcher and topic resolver (Week 1 refactoring)
        logger.info("Initializing PatternMatcher and TopicResolver...")
        pattern_matcher = PatternMatcher()
        topic_resolver = TopicResolver()
        logger.info("PatternMatcher and TopicResolver initialized successfully")

        if audit_logger:
            audit_logger.log_event("server_initialized", {"status": "ready"})

        # Warm cache if enabled
        if cache_warming:
            logger.info("Cache warming is enabled - will warm cache after server starts")
        else:
            logger.info("Cache warming is disabled")

        logger.info("=== Server Initialization Complete ===")
    except Exception as e:
        logger.error(f"Failed to initialize GraphQLTools: {e}", exc_info=True)
        if audit_logger:
            audit_logger.log_event(
                "server_initialization_failed",
                {"error": str(e)},
                level="error"
            )
        import traceback
        traceback.print_exc()
        sys.exit(1)


@mcp.tool()
async def query_graphql(
    query: str,
    variables: Optional[Dict[str, Any]] = None,
    user_question: Optional[str] = None
) -> Dict[str, Any]:
    r"""Execute a read-only GraphQL query against the KnowBe4 API.

    Args:
        query: GraphQL query string (mutations are not allowed).
        variables: Optional query variables as a dictionary.
        user_question: Optional original user question for logging context.

    Returns:
        Query results as a dictionary.

    Example:
        Query example with user question::

            query_graphql(
                query='''
                query GetUsers {
                    users(first: 10) {
                        nodes {
                            id
                            firstName
                            lastName
                        }
                    }
                }
                ''',
                user_question="Show me the first 10 users"
            )
    """
    import time
    import uuid

    start_time = time.time()
    # Generate unique request ID for correlation (SECURITY FIX: L1)
    request_id = str(uuid.uuid4())

    logger.info(f"query_graphql called (request_id: {request_id})")

    # Start conversation logging with user question if provided
    if conversation_logger:
        log_question = user_question if user_question else f"Execute GraphQL query: {query[:100]}..."
        conversation_logger.start_conversation(user_question=log_question, request_id=request_id)

    if not graphql_tools:
        logger.error("GraphQL tools not initialized")
        error_response = {"error": "Server not initialized"}
        if conversation_logger:
            conversation_logger.complete_conversation(error_response, success=False, error="Server not initialized")
        return error_response

    try:
        logger.debug(f"Executing query (length: {len(query)} chars)")

        # Log processing step
        if conversation_logger:
            conversation_logger.log_processing_step(
                "validate_query",
                {"query_length": len(query), "has_variables": variables is not None}
            )

        result = await graphql_tools.execute_query(query, variables, request_id=request_id)

        duration_ms = (time.time() - start_time) * 1000

        # Log tool call
        if conversation_logger:
            conversation_logger.log_tool_call(
                tool_name="query_graphql",
                parameters={"query": query[:200], "variables": variables},
                result=result,
                duration_ms=duration_ms,
                success=True
            )

        logger.info("Query executed successfully")
        response = {
            "success": True,
            "data": result
        }

        # Complete conversation logging
        if conversation_logger:
            conversation_logger.complete_conversation(response, success=True)

        return response

    except GraphQLQueryError as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.warning(f"Query validation error: {e}")

        error_response = {
            "success": False,  # type: ignore[dict-item]
            "error": str(e),
            "error_type": "validation_error"
        }

        # Log error
        if conversation_logger:
            conversation_logger.log_tool_call(
                tool_name="query_graphql",
                parameters={"query": query[:200], "variables": variables},
                duration_ms=duration_ms,
                success=False,
                error=str(e)
            )
            conversation_logger.complete_conversation(error_response, success=False, error=str(e))

        return error_response

    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.error(f"Query execution error: {e}", exc_info=True)

        error_response = {
            "success": False,  # type: ignore[dict-item]
            "error": str(e),
            "error_type": "execution_error"
        }

        # Log error
        if conversation_logger:
            conversation_logger.log_error(str(e), {"query": query[:200], "variables": variables})
            conversation_logger.complete_conversation(error_response, success=False, error=str(e))

        return error_response


@mcp.tool()
def get_schema_info() -> Dict[str, Any]:
    """Get information about the loaded GraphQL schema and security settings.

    Returns:
        Dictionary with schema metadata, PII mode, blocked fields, and limits.
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    return graphql_tools.get_schema_info()


@mcp.tool()
def set_pii_mode(enabled: bool) -> Dict[str, Any]:
    """Enable or disable PII (Personally Identifiable Information) mode.

    When disabled (default), queries containing PII fields like email,
    phone, address will be blocked. When enabled, all fields are accessible.

    Args:
        enabled: True to allow PII fields, False to block them.

    Returns:
        Status of the operation and current settings.
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        graphql_tools.set_pii_mode(enabled)
        return {
            "success": True,
            "pii_mode": enabled,
            "message": f"PII mode {'enabled' if enabled else 'disabled'}",
            "blocked_fields": list(graphql_tools.blocked_fields)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def add_blocked_field(field_name: str) -> Dict[str, Any]:
    """Add a field to the blocked list (only in non-PII mode).

    Args:
        field_name: Name of the field to block.

    Returns:
        Status of the operation.
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        graphql_tools.add_blocked_field(field_name)
        return {
            "success": True,
            "message": f"Field '{field_name}' added to blocked list",
            "blocked_fields": list(graphql_tools.blocked_fields)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def remove_blocked_field(field_name: str) -> Dict[str, Any]:
    """Remove a field from the blocked list.

    Args:
        field_name: Name of the field to unblock.

    Returns:
        Status of the operation.
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        graphql_tools.remove_blocked_field(field_name)
        return {
            "success": True,
            "message": f"Field '{field_name}' removed from blocked list",
            "blocked_fields": list(graphql_tools.blocked_fields)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def get_server_status() -> Dict[str, Any]:
    """Get the current server status and configuration.

    Returns:
        Server status, configuration, and available tools.
    """
    cache_stats = query_cache.get_stats()
    return {
        "status": "running",
        "initialized": graphql_tools is not None,
        "audit_logging": audit_logger is not None,
        "endpoint": os.getenv("GRAPHQL_ENDPOINT"),
        "pii_mode": graphql_tools.pii_mode if graphql_tools else None,
        "cache_stats": cache_stats,
        "tools_available": [
            "query_graphql",
            "get_quick_query",
            "list_quick_queries",
            "discover_queries",
            "suggest_query_for_question",
            "auto_answer",
            "list_available_queries",
            "get_query_field_info",
            "search_types",
            "get_enum_values",
            "get_schema_info",
            "get_schema_type_info",
            "set_pii_mode",
            "add_blocked_field",
            "remove_blocked_field",
            "get_server_status",
            "clear_cache"
        ]
    }


@mcp.tool()
async def get_quick_query(
    query_name: str,
    variables: Optional[Dict[str, Any]] = None,
    use_cache: bool = True,
    user_question: Optional[str] = None
) -> Dict[str, Any]:
    """Execute a pre-optimized query from the query library for faster responses.

    Args:
        query_name: Name of the query (e.g., 'TENANT_INFO', 'HIGH_RISK_USERS').
        variables: Optional variables for parameterized queries.
        use_cache: Whether to use cached results (default: True).
        user_question: Optional original user question for logging context.

    Returns:
        Query results with metadata.

    Example:
        get_quick_query(query_name="TENANT_INFO", user_question="What's my tenant info?")
        get_quick_query(query_name="FIND_USER_TEMPLATE", variables={"searchTerm": "John"}, user_question="Find user John")
    """
    import time
    import uuid

    start_time = time.time()
    # Generate unique request ID for correlation (SECURITY FIX: L1)
    request_id = str(uuid.uuid4())

    logger.info(f"get_quick_query called: {query_name} (request_id: {request_id})")

    # Start conversation logging with user question if provided
    if conversation_logger:
        log_question = user_question if user_question else f"Execute quick query: {query_name} with variables: {variables}"
        conversation_logger.start_conversation(user_question=log_question, request_id=request_id)

    if not graphql_tools:
        logger.error("GraphQL tools not initialized")
        error_response = {"error": "Server not initialized"}
        if conversation_logger:
            conversation_logger.complete_conversation(error_response, success=False, error="Server not initialized")
        return error_response

    # Get query from library
    query = QueryLibrary.get_query(query_name)
    if not query:
        available_queries = QueryLibrary.list_queries()
        error_response = {
            "success": False,  # type: ignore[dict-item]
            "error": f"Query '{query_name}' not found",
            "available_categories": available_queries  # type: ignore[dict-item]
        }
        if conversation_logger:
            conversation_logger.log_processing_step(
                "query_lookup",
                {"query_name": query_name, "found": False}
            )
            conversation_logger.complete_conversation(error_response, success=False, error=f"Query '{query_name}' not found")
        return error_response

    # Log query lookup
    if conversation_logger:
        conversation_logger.log_processing_step(
            "query_lookup",
            {"query_name": query_name, "found": True, "use_cache": use_cache}
        )

    # Check cache for non-parameterized queries
    cache_key = f"{query_name}:{json.dumps(variables, sort_keys=True) if variables else 'None'}"
    if use_cache and not variables:
        cached_result = query_cache.get(cache_key)
        if cached_result:
            logger.info(f"Returning cached result for {query_name}")
            duration_ms = (time.time() - start_time) * 1000

            response = {
                "success": True,
                "data": cached_result,
                "cached": True,
                "query_name": query_name
            }

            # Log cache hit
            if conversation_logger:
                conversation_logger.log_tool_call(
                    tool_name="get_quick_query",
                    parameters={"query_name": query_name, "variables": variables, "use_cache": use_cache},
                    result=cached_result,
                    duration_ms=duration_ms,
                    success=True
                )
                conversation_logger.log_processing_step(
                    "cache_hit",
                    {"query_name": query_name, "cache_key": cache_key}
                )
                conversation_logger.complete_conversation(response, success=True)

            return response

    # Execute query
    try:
        logger.debug(f"Executing quick query: {query_name}")

        # Log processing step
        if conversation_logger:
            conversation_logger.log_processing_step(
                "execute_query",
                {"query_name": query_name, "cached": False}
            )

        result = await graphql_tools.execute_query(query, variables, request_id=request_id)
        logger.info(f"Quick query executed successfully: {query_name}")

        duration_ms = (time.time() - start_time) * 1000

        # Cache result if no variables
        if not variables:
            query_cache.set(cache_key, result)
            if conversation_logger:
                conversation_logger.log_processing_step(
                    "cache_store",
                    {"query_name": query_name, "cache_key": cache_key}
                )

        # Extract context from successful query results (Phase 3)
        # Use safe context extraction to prevent failures from blocking query response
        await safe_context_extraction(query_name, result)

        response = {
            "success": True,
            "data": result,
            "cached": False,
            "query_name": query_name
        }

        # Log tool call
        if conversation_logger:
            conversation_logger.log_tool_call(
                tool_name="get_quick_query",
                parameters={"query_name": query_name, "variables": variables, "use_cache": use_cache},
                result=result,
                duration_ms=duration_ms,
                success=True
            )
            conversation_logger.complete_conversation(response, success=True)

        return response

    except GraphQLQueryError as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.warning(f"Quick query validation error: {e}")

        error_response = {
            "success": False,  # type: ignore[dict-item]
            "error": str(e),
            "error_type": "validation_error",
            "query_name": query_name
        }

        # Log error
        if conversation_logger:
            conversation_logger.log_tool_call(
                tool_name="get_quick_query",
                parameters={"query_name": query_name, "variables": variables, "use_cache": use_cache},
                duration_ms=duration_ms,
                success=False,
                error=str(e)
            )
            conversation_logger.complete_conversation(error_response, success=False, error=str(e))

        return error_response

    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.error(f"Quick query execution error: {e}", exc_info=True)

        error_response = {
            "success": False,  # type: ignore[dict-item]
            "error": str(e),
            "error_type": "execution_error",
            "query_name": query_name
        }

        # Log error
        if conversation_logger:
            conversation_logger.log_error(str(e), {"query_name": query_name, "variables": variables})
            conversation_logger.complete_conversation(error_response, success=False, error=str(e))

        return error_response


@mcp.tool()
def list_quick_queries() -> Dict[str, Any]:
    """List all available pre-optimized queries organized by category.

    Returns:
        Dictionary of categories with query names and descriptions.
    """
    queries_by_category = QueryLibrary.list_queries()

    # Add descriptions
    result = {}
    for category, query_names in queries_by_category.items():
        result[category] = [
            {
                "name": name,
                "description": QueryLibrary.get_query_description(name)
            }
            for name in query_names
        ]

    return {
        "success": True,
        "categories": result,
        "total_queries": sum(len(queries) for queries in queries_by_category.values())
    }


@mcp.tool()
def clear_cache(query_name: Optional[str] = None) -> Dict[str, Any]:
    """Clear the query cache.

    Args:
        query_name: Optional specific query to clear (clears all if not specified).

    Returns:
        Status of the operation.
    """
    if query_name:
        # Clear specific query cache
        removed = query_cache.remove(f"{query_name}:None")
        return {
            "success": True,
            "message": f"Cache cleared for {query_name}" if removed else f"No cache found for {query_name}",
            "cache_stats": query_cache.get_stats()
        }
    else:
        # Clear all cache
        query_cache.clear()
        return {
            "success": True,
            "message": "All cache cleared",
            "cache_stats": query_cache.get_stats()
        }


@mcp.tool()
def get_schema_type_info(type_name: str) -> Dict[str, Any]:
    """Get detailed information about a GraphQL schema type to help construct correct queries.

    This tool helps you discover available fields, their types, and valid values
    before writing queries, reducing trial-and-error.

    Args:
        type_name: Name of the GraphQL type (e.g., 'PhishingCampaign', 'User', 'Account').

    Returns:
        Type information including fields, their types, and descriptions.

    Example:
        get_schema_type_info(type_name="PhishingCampaign")
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        return graphql_tools.get_type_info(type_name)
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "hint": "Try get_schema_info() to see all available types first"
        }


@mcp.tool()
def list_available_queries(category: Optional[str] = None) -> Dict[str, Any]:
    """List all available GraphQL query root fields from the schema.

    This shows what queries you can execute at the root level.
    Use this to discover available queries before writing custom GraphQL.

    Args:
        category: Optional filter by keyword (e.g., 'phishing', 'training', 'user').

    Returns:
        List of available query fields with descriptions.

    Example:
        list_available_queries()
        list_available_queries(category="phishing")
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        return graphql_tools.list_query_fields(category)
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def get_query_field_info(field_name: str) -> Dict[str, Any]:
    """Get detailed information about a specific GraphQL query root field.

    This shows all available arguments for a query field, their types,
    whether they're required, and provides an example query structure.
    Use this before writing complex queries with arguments.

    Args:
        field_name: Name of the query field (e.g., 'users', 'phishingCampaigns', 'enrollments').

    Returns:
        Detailed field information including arguments, types, and example query.

    Example:
        get_query_field_info(field_name="users")
        get_query_field_info(field_name="phishingCampaigns")
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        return graphql_tools.get_query_field_info(field_name)
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def search_types(keyword: str) -> Dict[str, Any]:
    """Search for GraphQL types by keyword in the schema.

    This helps you discover available types when constructing queries.
    Useful for finding related types or exploring the schema structure.

    Args:
        keyword: Keyword to search for in type names (e.g., 'campaign', 'user', 'phishing').

    Returns:
        List of matching types with their kind and description.

    Example:
        search_types(keyword="campaign")
        search_types(keyword="template")
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        return graphql_tools.search_types(keyword)
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def get_enum_values(enum_name: str) -> Dict[str, Any]:
    """Get all possible values for an enum type.

    Enums have a fixed set of possible values. Use this to discover
    valid values for enum fields before using them in queries.

    Args:
        enum_name: Name of the enum type (e.g., 'UserStatus', 'EnrollmentStatus', 'CampaignType').

    Returns:
        List of valid enum values with descriptions.

    Example:
        get_enum_values(enum_name="UserStatus")
        get_enum_values(enum_name="EnrollmentStatus")
    """
    if not graphql_tools:
        return {"error": "Server not initialized"}

    try:
        return graphql_tools.get_enum_values(enum_name)
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def discover_queries(topic: str) -> Dict[str, Any]:
    """Help discover available queries for a topic and get clarifying questions to ask the user.

    This tool helps Claude understand what queries are available for a given topic
    and provides suggested clarifying questions to narrow down vague user requests.

    IMPORTANT FOR CLAUDE:
    When a user's request is vague or unclear, use this tool to:
    1. Discover what queries are available for that topic
    2. Get suggested clarifying questions to ask the user
    3. Present options to the user before executing a query

    Args:
        topic: What the user is asking about (e.g., "users", "training", "security", "phishing", "dashboard", "groups", "audit", "templates").

    Returns:
        Available queries, their descriptions, and clarifying questions to ask the user.

    Example:
        # User says: "Show me training stuff"
        discover_queries(topic="training")
        # Returns queries about training campaigns, completion rates, enrollments, etc.
        # And suggests questions like "Do you want active campaigns or completion stats?"
    """
    # Use the TopicResolver class (Week 1 refactoring)
    if not topic_resolver:
        return {
            "success": False,
            "error": "Topic resolver not initialized",
            "topic": topic
        }

    return topic_resolver.resolve(topic)


# NOTE: Legacy inline TOPIC_MAP (~400 lines) removed during Week 1 refactoring
# Topic mappings are now maintained in topics/topic_definitions.py and used via TopicResolver class




@mcp.tool()
def suggest_query_for_question(user_question: str) -> Dict[str, Any]:
    """Analyze a user question and suggest the best query to use with confidence level.

    This tool uses pattern matching to automatically identify the best pre-optimized
    query for a user's question, reducing trial-and-error and improving response times.

    IMPORTANT FOR CLAUDE:
    Use this tool when you receive a user question to get immediate query suggestions
    before attempting to write custom GraphQL or manually selecting a query.

    Args:
        user_question: The user's original question or request.

    Returns:
        Suggested query with confidence level, required variables, and alternatives.

    Example:
        suggest_query_for_question("Which NXTThingRPO Managers haven't completed their training")
        # Returns: INCOMPLETE_ENROLLMENTS_TEMPLATE with high confidence
    """
    # Use the PatternMatcher class (Week 1 refactoring)
    if not pattern_matcher:
        return {
            "success": False,
            "error": "Pattern matcher not initialized",
            "user_question": user_question
        }

    return pattern_matcher.suggest_query(user_question)


# NOTE: Legacy inline pattern definitions (~200 lines) removed during Week 1 refactoring
# Patterns are now maintained in patterns/pattern_definitions.py and used via PatternMatcher class

# NOTE: Formatting and helper functions moved to formatters/ and helpers/ modules (Week 3 refactoring)
# Previously defined inline at lines 987-1951 (~965 lines)
# Now imported from formatters and helpers modules for better code organization
# - enhance_error_message() → formatters/error_formatter.py
# - format_smart_summary() → formatters/result_formatter.py
# - format_result_for_question() → formatters/result_formatter.py
# - format_as_*() functions → formatters/result_formatter.py
# - search_campaigns_by_name() → helpers/nlp_helpers.py
# - search_users_by_name() → helpers/nlp_helpers.py
# - extract_variables_from_question() → helpers/nlp_helpers.py
# - FOLLOW_UP_SUGGESTIONS → helpers/dashboard_helpers.py
# - generate_follow_up_suggestions() → helpers/dashboard_helpers.py
# - detect_and_execute_dashboard() → helpers/dashboard_helpers.py


@mcp.tool()
async def auto_answer(user_question: str) -> Dict[str, Any]:
    """Automatically analyze question, select best query, and execute it.

    This is the ONE-CLICK solution for user questions - it combines
    suggest_query_for_question() with automatic execution for simple queries.

    When a query needs variables (like campaignId), this tool will guide you
    through the workflow to get those variables first.

    Args:
        user_question: User's natural language question.

    Returns:
        Query results with metadata about what was executed.

    Example:
        auto_answer("What's our organization risk score?")
        # Automatically suggests and executes ORGANIZATION_RISK_SCORE

        auto_answer("Who hasn't completed training?")
        # Returns workflow to get campaign ID first, then execute
    """
    import uuid
    import time

    start_time = time.time()
    request_id = str(uuid.uuid4())

    logger.info(f"auto_answer called: {user_question[:100]}... (request_id: {request_id})")

    if conversation_logger:
        conversation_logger.start_conversation(user_question=user_question, request_id=request_id)
        conversation_logger.log_processing_step("auto_answer_start", {"question": user_question})

    # Step 0: Check if this is a dashboard/overview question (Composite Query Detection)
    dashboard_result = await detect_and_execute_dashboard(user_question)
    if dashboard_result:
        if conversation_logger:
            conversation_logger.log_processing_step(
                "dashboard_detected",
                {
                    "dashboard_type": dashboard_result["dashboard_type"],
                    "queries_count": len(dashboard_result["queries_executed"])
                }
            )
            conversation_logger.complete_conversation(dashboard_result, success=True)

        logger.info(f"Dashboard query returned: {dashboard_result['dashboard_type']}")
        return dashboard_result

    # Step 1: Suggest query using pattern matching
    suggestion = suggest_query_for_question(user_question)  # type: ignore[operator]

    if conversation_logger:
        conversation_logger.log_processing_step(
            "query_suggestion",
            {
                "success": suggestion.get("success"),
                "suggested_query": suggestion.get("suggested_query"),
                "confidence": suggestion.get("confidence")
            }
        )

    if not suggestion.get("success"):
        # Question too vague - return clarifying questions
        if conversation_logger:
            conversation_logger.log_processing_step("needs_clarification", suggestion)
            conversation_logger.complete_conversation(suggestion, success=False, error="Question needs clarification")

        return {
            "success": False,
            "answer_type": "needs_clarification",
            "user_question": user_question,
            "message": "Your question needs more detail. Here are some suggestions:",
            "possible_topics": suggestion.get("possible_topics", []),
            "suggestion": suggestion.get("suggestion"),
            "tip": suggestion.get("tip"),
            "next_step": "Use discover_queries(topic='...') with one of the suggested topics, or rephrase your question to be more specific"
        }

    query_name = suggestion["suggested_query"]
    variables_needed = suggestion.get("variables_needed", [])
    confidence = suggestion["confidence"]

    if conversation_logger:
        conversation_logger.log_processing_step(
            "query_selected",
            {
                "query": query_name,
                "confidence": confidence,
                "requires_variables": len(variables_needed) > 0
            }
        )

    # Step 2: Check if we need variables
    if variables_needed:
        # Check if we have context for these variables (Phase 3)
        if conversation_context.has_context_for(variables_needed):
            # Auto-fill variables from context
            auto_variables = {}
            for var in variables_needed:
                auto_variables[var] = conversation_context.get_variable(var)

            logger.info(f"Auto-filled variables from context: {list(auto_variables.keys())}")

            if conversation_logger:
                conversation_logger.log_processing_step(
                    "context_auto_fill",
                    {
                        "variables": auto_variables,
                        "from_context": True
                    }
                )

            # Execute query with auto-filled variables
            try:
                result = await get_quick_query(  # type: ignore[operator]
                    query_name=query_name,
                    variables=auto_variables,
                    use_cache=True,
                    user_question=user_question
                )

                duration_ms = (time.time() - start_time) * 1000

                if result.get("success"):
                    # Format the results with question-aware formatting (Phase 3.2)
                    formatted_result = format_result_for_question(user_question, query_name, result["data"])

                    # Record query for preference learning (Phase 4.2)
                    user_preferences.record_query(
                        query_name,
                        auto_variables,
                        formatted_result.get("format_type", "summary")
                    )

                    # Generate follow-up suggestions (Phase 4.3)
                    context_status = {
                        "campaignId": conversation_context.get_variable("campaignId") is not None,
                        "userId": conversation_context.get_variable("userId") is not None,
                        "groupId": conversation_context.get_variable("groupId") is not None
                    }
                    suggestions = generate_follow_up_suggestions(query_name, context_status)

                    response = {
                        "success": True,
                        "answer_type": "context_aware_answer",
                        "context_used": True,
                        "auto_filled_variables": auto_variables,
                        "user_question": user_question,
                        "query_executed": query_name,
                        "confidence": confidence,
                        "cached": result.get("cached", False),
                        "execution_time_ms": duration_ms,
                        "message": f"Used context from previous conversation to auto-fill {', '.join(variables_needed)}",
                        "reasoning": suggestion.get("reasoning"),
                        "follow_up_suggestions": suggestions if suggestions else None,
                        **formatted_result
                    }

                    if conversation_logger:
                        conversation_logger.log_processing_step(
                            "context_auto_execute_success",
                            {
                                "query": query_name,
                                "variables_filled": list(auto_variables.keys()),
                                "duration_ms": duration_ms
                            }
                        )
                        conversation_logger.complete_conversation(response, success=True)

                    logger.info(f"Context-aware auto_answer succeeded: {query_name} in {duration_ms:.0f}ms")
                    return response
                else:
                    # Query failed - fall through to workflow suggestion
                    logger.warning(f"Context-aware query failed: {result.get('error')}")
            except Exception as e:
                logger.warning(f"Context-aware execution failed: {e}")
                # Fall through to NLP extraction and workflow suggestion

        # Phase 4.1: Try NLP extraction before falling back to workflow
        try:
            logger.info(f"Attempting NLP variable extraction from question")
            nlp_extracted = await extract_variables_from_question(
                user_question,
                variables_needed,
                conversation_context,
                graphql_tools
            )

            if nlp_extracted and any(var in nlp_extracted for var in variables_needed):
                # We found at least some variables via NLP
                logger.info(f"NLP extracted variables: {list(nlp_extracted.keys())}")

                if conversation_logger:
                    conversation_logger.log_processing_step(
                        "nlp_extraction",
                        {
                            "extracted": {k: v for k, v in nlp_extracted.items() if not k.startswith("_")},
                            "confidence": {k: v for k, v in nlp_extracted.items() if k.startswith("_")}
                        }
                    )

                # Execute query with NLP-extracted variables
                result = await get_quick_query(  # type: ignore[operator]
                    query_name=query_name,
                    variables={k: v for k, v in nlp_extracted.items() if not k.startswith("_")},
                    use_cache=True,
                    user_question=user_question
                )

                duration_ms = (time.time() - start_time) * 1000

                if result.get("success"):
                    # Format the results with question-aware formatting
                    formatted_result = format_result_for_question(user_question, query_name, result["data"])

                    # Record query for preference learning (Phase 4.2)
                    user_preferences.record_query(
                        query_name,
                        {k: v for k, v in nlp_extracted.items() if not k.startswith("_")},
                        formatted_result.get("format_type", "summary")
                    )

                    # Generate follow-up suggestions (Phase 4.3)
                    context_status = {
                        "campaignId": conversation_context.get_variable("campaignId") is not None,
                        "userId": conversation_context.get_variable("userId") is not None,
                        "groupId": conversation_context.get_variable("groupId") is not None
                    }
                    suggestions = generate_follow_up_suggestions(query_name, context_status)

                    response = {
                        "success": True,
                        "answer_type": "nlp_extracted_answer",
                        "nlp_extraction_used": True,
                        "extracted_variables": {k: v for k, v in nlp_extracted.items() if not k.startswith("_")},
                        "extraction_confidence": {k: v for k, v in nlp_extracted.items() if k.startswith("_")},
                        "user_question": user_question,
                        "query_executed": query_name,
                        "confidence": confidence,
                        "cached": result.get("cached", False),
                        "execution_time_ms": duration_ms,
                        "message": f"Extracted {', '.join([k for k in nlp_extracted.keys() if not k.startswith('_')])} from your question",
                        "reasoning": suggestion.get("reasoning"),
                        "follow_up_suggestions": suggestions if suggestions else None,
                        **formatted_result
                    }

                    if conversation_logger:
                        conversation_logger.log_processing_step(
                            "nlp_auto_execute_success",
                            {
                                "query": query_name,
                                "variables_extracted": list(nlp_extracted.keys()),
                                "duration_ms": duration_ms
                            }
                        )
                        conversation_logger.complete_conversation(response, success=True)

                    logger.info(f"NLP-extracted auto_answer succeeded: {query_name} in {duration_ms:.0f}ms")
                    return response

        except Exception as e:
            logger.warning(f"NLP extraction failed or incomplete: {e}")
            # Fall through to workflow suggestion

        # Multi-step workflow needed (no context available, NLP extraction failed)
        workflow_steps = suggestion.get("workflow", [])
        get_variables_from = suggestion.get("get_variables_from", {})

        if conversation_logger:
            conversation_logger.log_processing_step(
                "needs_workflow",
                {"variables": variables_needed, "workflow": workflow_steps}
            )
            conversation_logger.complete_conversation(
                {"requires_workflow": True, "query": query_name},
                success=True
            )

        return {
            "success": True,
            "answer_type": "needs_workflow",
            "user_question": user_question,
            "query_suggested": query_name,
            "confidence": confidence,
            "message": f"To answer '{user_question}', I need to execute a multi-step workflow:",
            "workflow_steps": workflow_steps,
            "variables_needed": variables_needed,
            "how_to_get_variables": get_variables_from,
            "next_step": f"First execute the prerequisite queries to get {', '.join(variables_needed)}, then execute {query_name}",
            "reasoning": suggestion.get("reasoning"),
            "example": suggestion.get("example")
        }

    # Step 3: Execute query (no variables needed)
    try:
        if conversation_logger:
            conversation_logger.log_processing_step("executing_query", {"query": query_name})

        logger.info(f"auto_answer executing: {query_name}")

        result = await get_quick_query(  # type: ignore[operator]
            query_name=query_name,
            use_cache=True,
            user_question=user_question
        )

        duration_ms = (time.time() - start_time) * 1000

        if result.get("success"):
            # Format the results with question-aware formatting (Phase 3.2)
            formatted_result = format_result_for_question(user_question, query_name, result["data"])

            # Record query for preference learning (Phase 4.2)
            user_preferences.record_query(
                query_name,
                {},  # No variables for direct queries
                formatted_result.get("format_type", "summary")
            )

            # Generate follow-up suggestions (Phase 4.3)
            context_status = {
                "campaignId": conversation_context.get_variable("campaignId") is not None,
                "userId": conversation_context.get_variable("userId") is not None,
                "groupId": conversation_context.get_variable("groupId") is not None
            }
            suggestions = generate_follow_up_suggestions(query_name, context_status)

            response = {
                "success": True,
                "answer_type": "direct_answer",
                "user_question": user_question,
                "query_executed": query_name,
                "confidence": confidence,
                "cached": result.get("cached", False),
                "execution_time_ms": duration_ms,
                "message": f"Answer based on {query_name} (confidence: {confidence}, cached: {result.get('cached', False)})",
                "reasoning": suggestion.get("reasoning"),
                "follow_up_suggestions": suggestions if suggestions else None,
                **formatted_result  # Merge formatted results (includes summary or data)
            }

            if conversation_logger:
                conversation_logger.log_processing_step(
                    "auto_answer_success",
                    {
                        "query": query_name,
                        "cached": result.get("cached"),
                        "duration_ms": duration_ms,
                        "formatted": formatted_result.get("formatted", False)
                    }
                )
                conversation_logger.complete_conversation(response, success=True)

            logger.info(f"auto_answer succeeded: {query_name} in {duration_ms:.0f}ms (formatted: {formatted_result.get('formatted', False)})")
            return response
        else:
            # Query failed - enhance error message
            error_msg = result.get("error", "Unknown error")
            enhanced_error = enhance_error_message(error_msg, query_name, None)

            error_response = {
                "success": False,
                "answer_type": "error",
                "user_question": user_question,
                "query_attempted": query_name,
                "confidence": confidence,
                **enhanced_error,
                "fallback_queries": suggestion.get("fallback_queries", []),
                "next_step": "Try one of the fallback queries or rephrase your question"
            }

            if conversation_logger:
                conversation_logger.log_processing_step(
                    "auto_answer_error",
                    {"query": query_name, "error": error_msg}
                )
                conversation_logger.complete_conversation(error_response, success=False, error=error_msg)

            logger.warning(f"auto_answer query failed: {query_name} - {error_msg}")
            return error_response

    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.error(f"auto_answer exception: {e}", exc_info=True)

        enhanced_error = enhance_error_message(str(e), query_name, None)

        error_response = {
            "success": False,
            "answer_type": "error",
            "user_question": user_question,
            "query_attempted": query_name,
            **enhanced_error
        }

        if conversation_logger:
            conversation_logger.log_error(str(e), {"query": query_name, "question": user_question})
            conversation_logger.complete_conversation(error_response, success=False, error=str(e))

        return error_response


async def main():
    """Run the MCP server."""
    try:
        logger.info("=" * 70)
        logger.info("MCP Server for KnowBe4 GraphQL API Starting...")
        logger.info("=" * 70)

        initialize_server()

        # Warm cache if enabled
        cache_warming = os.getenv("CACHE_WARMING", "true").lower() == "true"
        if cache_warming:
            await warm_cache_on_startup()

        logger.info("=" * 70)
        logger.info("Server ready - starting MCP protocol handler")
        logger.info("=" * 70)

        await mcp.run_async()
    except Exception as e:
        logger.critical(f"Fatal error in main: {e}", exc_info=True)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
