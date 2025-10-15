"""GraphQL Tools for KnowBe4 MCP Server.

Schema loading, validation, and query execution with security controls.
"""

import json
import os
import time
from pathlib import Path
from typing import Optional, Dict, Any, List, Set
from gql import Client, gql
from gql.transport.aiohttp import AIOHTTPTransport
from audit_logger import AuditLogger


class GraphQLQueryError(Exception):
    """Custom exception for GraphQL query errors."""

    pass


class RateLimiter:
    """Simple rate limiter for GraphQL queries (SECURITY FIX: M2).

    Implements a sliding window rate limiter to prevent API abuse.
    """

    def __init__(self, max_queries: int = 100, window_seconds: int = 60):
        """Initialize rate limiter.

        Args:
            max_queries: Maximum number of queries allowed in the time window.
            window_seconds: Time window in seconds.
        """
        self.max_queries = max_queries
        self.window_seconds = window_seconds
        self.query_timestamps: List[float] = []

    def check_rate_limit(self) -> None:
        """Check if rate limit is exceeded.

        Raises:
            GraphQLQueryError: If rate limit is exceeded.
        """
        now = time.time()

        # Remove timestamps older than the window
        self.query_timestamps = [
            ts for ts in self.query_timestamps
            if now - ts < self.window_seconds
        ]

        # Check if limit exceeded
        if len(self.query_timestamps) >= self.max_queries:
            raise GraphQLQueryError(
                f"Rate limit exceeded: {self.max_queries} queries per {self.window_seconds} seconds. "
                f"Please wait before making more requests."
            )

        # Record this query
        self.query_timestamps.append(now)

    def get_stats(self) -> Dict[str, Any]:
        """Get current rate limiter statistics."""
        now = time.time()
        recent_queries = [
            ts for ts in self.query_timestamps
            if now - ts < self.window_seconds
        ]

        return {
            "queries_in_window": len(recent_queries),
            "max_queries": self.max_queries,
            "window_seconds": self.window_seconds,
            "queries_remaining": max(0, self.max_queries - len(recent_queries))
        }


class GraphQLTools:
    """Handles GraphQL schema loading, validation, and execution.

    Includes built-in security controls and PII filtering.
    """

    # Default PII fields to exclude (can be overridden)
    DEFAULT_PII_FIELDS = {
        "email",
        "emailAddress",
        "phoneNumber",
        "phone",
        "address",
        "streetAddress",
        "personalEmail",
        "dateOfBirth",
        "ssn",
        "socialSecurityNumber",
        "passport",
        "driverLicense",
        "creditCard",
        "bankAccount"
    }

    # KnowBe4 query complexity limit
    MAX_QUERY_LINES = 150

    # Maximum query size in bytes (SECURITY FIX: M3)
    MAX_QUERY_SIZE = 100_000  # 100KB

    def __init__(
        self,
        endpoint: str,
        api_key: str,
        schema_path: str = "config/schema.json",
        audit_logger: Optional[AuditLogger] = None,
        pii_mode: bool = False,
        verbose_errors: bool = True
    ):
        """Initialize GraphQL tools.

        Args:
            endpoint: GraphQL API endpoint URL.
            api_key: KnowBe4 Product API Key.
            schema_path: Path to GraphQL schema file.
            audit_logger: Audit logger instance.
            pii_mode: Whether to allow PII fields (default: False).
            verbose_errors: Whether to include detailed schema info in errors (SECURITY FIX: L2).
        """
        self.endpoint = endpoint
        self.api_key = api_key
        self.schema_path = Path(schema_path)
        self.audit_logger = audit_logger
        self.pii_mode = pii_mode
        self.verbose_errors = verbose_errors

        self.schema: Optional[Dict[str, Any]] = None
        self.client: Optional[Client] = None
        self.blocked_fields: Set[str] = set() if pii_mode else self.DEFAULT_PII_FIELDS.copy()

        # Initialize rate limiter (SECURITY FIX: M2)
        self.rate_limiter = RateLimiter(max_queries=100, window_seconds=60)

        self._load_schema()
        self._initialize_client()

    def _load_schema(self) -> None:
        """Load GraphQL schema from JSON file."""
        if not self.schema_path.exists():
            error_msg = f"Schema file not found: {self.schema_path}"
            if self.audit_logger:
                self.audit_logger.log_event(
                    "schema_load_failed",
                    {"error": error_msg, "path": str(self.schema_path)},
                    level="error"
                )
            raise FileNotFoundError(error_msg)

        try:
            with open(self.schema_path, 'r') as f:
                self.schema = json.load(f)

            if self.audit_logger:
                self.audit_logger.log_event(
                    "schema_loaded",
                    {
                        "path": str(self.schema_path),
                        "pii_mode": self.pii_mode,
                        "blocked_fields_count": len(self.blocked_fields)
                    }
                )
        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON in schema file: {e}"
            if self.audit_logger:
                self.audit_logger.log_event(
                    "schema_parse_failed",
                    {"error": error_msg},
                    level="error"
                )
            raise ValueError(error_msg)

    def _initialize_client(self) -> None:
        """Initialize GQL client with authentication and timeout configuration (M2: SECURITY FIX)."""
        # Get timeout configuration from environment (with sensible defaults)
        total_timeout = int(os.getenv("GRAPHQL_TIMEOUT_TOTAL", "30"))
        connect_timeout = int(os.getenv("GRAPHQL_TIMEOUT_CONNECT", "5"))
        read_timeout = int(os.getenv("GRAPHQL_TIMEOUT_READ", "25"))

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # Configure timeouts for reliability (M2: SECURITY FIX)
        # NOTE: gql's AIOHTTPTransport expects a simple numeric timeout (seconds),
        # not a ClientTimeout object. It will create the ClientTimeout internally.
        # Using total_timeout as the overall timeout limit.

        transport = AIOHTTPTransport(
            url=self.endpoint,
            headers=headers,
            timeout=total_timeout  # Simple numeric timeout in seconds
        )

        self.client = Client(
            transport=transport,
            fetch_schema_from_transport=False
        )

        if self.audit_logger:
            self.audit_logger.log_event(
                "client_initialized",
                {
                    "endpoint": self.endpoint,
                    "timeout_total": total_timeout,
                    "timeout_connect": connect_timeout,
                    "timeout_read": read_timeout
                }
            )

    def validate_query(self, query: str) -> None:
        """Validate GraphQL query for security compliance.

        Args:
            query: GraphQL query string.

        Raises:
            GraphQLQueryError: If query violates security rules.
        """
        # Check rate limit (SECURITY FIX: M2)
        try:
            self.rate_limiter.check_rate_limit()
        except GraphQLQueryError as e:
            # Log rate limit exceeded
            if self.audit_logger:
                self.audit_logger.log_security_event(
                    "rate_limit_exceeded",
                    str(e),
                    query=None,  # Don't log query for rate limit
                    severity="medium"
                )
            raise

        # Check query size (SECURITY FIX: M3)
        query_size = len(query.encode('utf-8'))
        if query_size > self.MAX_QUERY_SIZE:
            error_msg = f"Query exceeds maximum size ({query_size} > {self.MAX_QUERY_SIZE} bytes)"
            if self.audit_logger:
                self.audit_logger.log_security_event(
                    "query_size_exceeded",
                    error_msg,
                    query=query[:100],  # Only log first 100 chars
                    severity="medium"
                )
            raise GraphQLQueryError(error_msg)

        # Check for mutations
        if "mutation" in query.lower():
            error_msg = "Mutations are not allowed (read-only mode)"
            if self.audit_logger:
                self.audit_logger.log_security_event(
                    "mutation_blocked",
                    error_msg,
                    query=query,
                    severity="high"
                )
            raise GraphQLQueryError(error_msg)

        # Check query complexity (line count)
        line_count = len([line for line in query.split('\n') if line.strip()])
        if line_count > self.MAX_QUERY_LINES:
            error_msg = f"Query exceeds complexity limit ({line_count} > {self.MAX_QUERY_LINES} lines)"
            if self.audit_logger:
                self.audit_logger.log_security_event(
                    "complexity_limit_exceeded",
                    error_msg,
                    query=query,
                    severity="medium"
                )
            raise GraphQLQueryError(error_msg)

        # Check query depth (DoS prevention) - C2: SECURITY FIX
        self._check_query_depth(query)

        # Check for blocked PII fields with improved detection (SECURITY FIX: M1)
        if not self.pii_mode and self.blocked_fields:
            found_pii_fields = self._detect_pii_fields(query)
            if found_pii_fields:
                error_msg = f"Query contains blocked PII fields: {', '.join(found_pii_fields)}"
                if self.audit_logger:
                    self.audit_logger.log_security_event(
                        "pii_field_blocked",
                        error_msg,
                        query=query,
                        severity="high"
                    )
                raise GraphQLQueryError(error_msg)

    def _detect_pii_fields(self, query: str) -> List[str]:
        """Detect PII fields in GraphQL query with improved pattern matching (SECURITY FIX: M1).

        Uses multiple detection strategies to prevent bypass:
        1. Regex with word boundaries
        2. Field selection pattern matching
        3. Alias detection
        4. Case-insensitive with common variations

        Args:
            query: GraphQL query string.

        Returns:
            List of detected PII field names.
        """
        import re

        found_fields = []
        query_normalized = re.sub(r'\s+', ' ', query)  # Normalize whitespace

        for field in self.blocked_fields:
            field_lower = field.lower()

            # Strategy 1: Word boundary matching (catches most cases)
            # Matches: "email ", "email}", "email,", "email)", etc.
            pattern1 = r'\b' + re.escape(field_lower) + r'\b'
            if re.search(pattern1, query_normalized, re.IGNORECASE):
                found_fields.append(field)
                continue

            # Strategy 2: Field selection pattern (after { or comma, before colon or newline)
            # Matches: "{email", ", email", "email:", "email "
            pattern2 = r'[\{,]\s*' + re.escape(field_lower) + r'\s*[\s:\}]'
            if re.search(pattern2, query_normalized, re.IGNORECASE):
                found_fields.append(field)
                continue

            # Strategy 3: Alias pattern (aliasName: email)
            # Matches: "someAlias: email"
            pattern3 = r':\s*' + re.escape(field_lower) + r'\b'
            if re.search(pattern3, query_normalized, re.IGNORECASE):
                found_fields.append(field)
                continue

            # Strategy 4: Check for common variations
            # snake_case: phone_number, email_address
            # Variations with underscores or without
            variations = [
                field_lower.replace('_', ''),  # Remove underscores
                field_lower.replace('_', ' '),  # Replace with space
                ''.join([c if c.islower() or c.isdigit() else f'_{c.lower()}' for c in field]).strip('_'),  # camelCase to snake_case
            ]

            for variation in variations:
                if variation and variation != field_lower:
                    pattern_var = r'\b' + re.escape(variation) + r'\b'
                    if re.search(pattern_var, query_normalized, re.IGNORECASE):
                        found_fields.append(field)
                        break

        return list(set(found_fields))  # Remove duplicates

    def _check_query_depth(self, query: str, max_depth: Optional[int] = None) -> None:
        """Check query nesting depth to prevent DoS attacks (C2: SECURITY FIX).

        This validates that GraphQL queries don't have excessive nesting which could
        cause resource exhaustion on the API server.

        Args:
            query: GraphQL query string.
            max_depth: Maximum allowed nesting depth (default: from env or 10).

        Raises:
            GraphQLQueryError: If query exceeds max depth.
        """
        # Get max depth from environment or use default
        if max_depth is None:
            max_depth = int(os.getenv("MAX_QUERY_DEPTH", "10"))

        depth = 0
        max_seen = 0

        # Count nesting by tracking curly braces
        for char in query:
            if char == '{':
                depth += 1
                max_seen = max(max_seen, depth)
            elif char == '}':
                depth -= 1

        if max_seen > max_depth:
            error_msg = f"Query nesting exceeds maximum depth ({max_seen} > {max_depth})"
            if self.audit_logger:
                self.audit_logger.log_security_event(
                    "query_depth_exceeded",
                    error_msg,
                    query=query[:200],  # Only log first 200 chars
                    severity="high"
                )
            raise GraphQLQueryError(error_msg)

    async def execute_query(
        self,
        query: str,
        variables: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a GraphQL query with validation and audit logging.

        Args:
            query: GraphQL query string.
            variables: Query variables.
            request_id: Optional request ID for log correlation (SECURITY FIX: L1).

        Returns:
            Query result as dictionary.

        Raises:
            GraphQLQueryError: If query validation or execution fails.
        """
        import time

        start_time = time.time()

        try:
            # Validate query
            self.validate_query(query)

            # Ensure client is initialized
            assert self.client is not None, "GraphQL client not initialized"

            # Execute query
            parsed_query = gql(query)
            async with self.client as session:
                result = await session.execute(
                    parsed_query,
                    variable_values=variables
                )

            duration_ms = (time.time() - start_time) * 1000

            # Log successful execution
            if self.audit_logger:
                self.audit_logger.log_query(
                    query=query,
                    variables=variables,
                    response_data=result,
                    status="success",
                    duration_ms=duration_ms,
                    pii_mode=self.pii_mode,
                    request_id=request_id
                )

            return result

        except GraphQLQueryError as e:
            duration_ms = (time.time() - start_time) * 1000
            if self.audit_logger:
                self.audit_logger.log_query(
                    query=query,
                    variables=variables,
                    status="blocked",
                    duration_ms=duration_ms,
                    pii_mode=self.pii_mode,
                    error=str(e),
                    request_id=request_id
                )
            raise

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = f"Query execution failed: {str(e)}"
            if self.audit_logger:
                self.audit_logger.log_query(
                    query=query,
                    variables=variables,
                    status="error",
                    duration_ms=duration_ms,
                    pii_mode=self.pii_mode,
                    error=error_msg,
                    request_id=request_id
                )
            raise GraphQLQueryError(error_msg)

    def get_schema_info(self) -> Dict[str, Any]:
        """Get information about the loaded schema.

        Returns:
            Dictionary with schema metadata.
        """
        if not self.schema:
            return {"error": "No schema loaded"}

        return {
            "schema_loaded": True,
            "pii_mode": self.pii_mode,
            "blocked_fields": list(self.blocked_fields),
            "max_query_lines": self.MAX_QUERY_LINES,
            "endpoint": self.endpoint
        }

    def add_blocked_field(self, field_name: str) -> None:
        """Add a field to the blocked list.

        Args:
            field_name: Field name to block.
        """
        self.blocked_fields.add(field_name)
        if self.audit_logger:
            self.audit_logger.log_event(
                "field_blocked",
                {"field": field_name}
            )

    def remove_blocked_field(self, field_name: str) -> None:
        """Remove a field from the blocked list.

        Args:
            field_name: Field name to unblock.
        """
        self.blocked_fields.discard(field_name)
        if self.audit_logger:
            self.audit_logger.log_event(
                "field_unblocked",
                {"field": field_name}
            )

    def set_pii_mode(self, enabled: bool) -> None:
        """Enable or disable PII mode.

        Args:
            enabled: True to allow PII fields, False to block them.
        """
        old_mode = self.pii_mode
        self.pii_mode = enabled

        if enabled:
            self.blocked_fields.clear()
        else:
            self.blocked_fields = self.DEFAULT_PII_FIELDS.copy()

        if self.audit_logger:
            self.audit_logger.log_event(
                "pii_mode_changed",
                {
                    "old_mode": old_mode,
                    "new_mode": enabled,
                    "blocked_fields_count": len(self.blocked_fields)
                }
            )

    def get_type_info(self, type_name: str) -> Dict[str, Any]:
        """Get detailed information about a GraphQL schema type.

        This helps discover available fields and their types to construct correct queries.

        Args:
            type_name: Name of the GraphQL type (e.g., 'PhishingCampaign', 'User').

        Returns:
            Dictionary with type information including fields.

        Raises:
            GraphQLQueryError: If type not found in schema.
        """
        if not self.schema:
            return {"error": "No schema loaded"}

        # Find the type in the schema
        # Handle both formats: {"__schema": ...} and {"data": {"__schema": ...}}
        if "__schema" in self.schema:
            types = self.schema.get("__schema", {}).get("types", [])
        else:
            types = self.schema.get("data", {}).get("__schema", {}).get("types", [])

        type_info = None
        for t in types:
            if t.get("name") == type_name:
                type_info = t
                break

        if not type_info:
            # Suggest similar type names (only if verbose errors enabled - SECURITY FIX: L2)
            if self.verbose_errors:
                similar_names = [t.get("name") for t in types if type_name.lower() in t.get("name", "").lower()][:5]
                return {
                    "success": False,
                    "error": f"Type '{type_name}' not found in schema",
                    "suggestions": similar_names if similar_names else ["Try get_schema_info() to see available types"]
                }
            else:
                return {
                    "success": False,
                    "error": f"Type '{type_name}' not found in schema"
                }

        # Extract field information
        fields = type_info.get("fields", [])
        if not fields:
            return {
                "success": True,
                "type_name": type_name,
                "kind": type_info.get("kind"),
                "message": f"{type_name} has no fields (might be an enum or scalar)"
            }

        # Format field information
        field_list = []
        for field in fields:
            field_type = field.get("type", {})
            type_str = self._format_type(field_type)

            field_list.append({
                "name": field.get("name"),
                "type": type_str,
                "description": field.get("description") or "No description"
            })

        return {
            "success": True,
            "type_name": type_name,
            "kind": type_info.get("kind"),
            "description": type_info.get("description") or "No description",
            "field_count": len(field_list),
            "fields": field_list[:20],  # Limit to 20 fields for readability
            "total_fields": len(fields),
            "note": "Use these exact field names in your queries" if len(fields) > 20 else None
        }

    def _format_type(self, type_obj: Dict[str, Any]) -> str:
        """Format a GraphQL type object into a readable string.

        Args:
            type_obj: Type object from schema.

        Returns:
            Formatted type string (e.g., 'String!', '[User]').
        """
        if not type_obj:
            return "Unknown"

        kind = type_obj.get("kind")

        if kind == "NON_NULL":
            inner = self._format_type(type_obj.get("ofType", {}))
            return f"{inner}!"
        elif kind == "LIST":
            inner = self._format_type(type_obj.get("ofType", {}))
            return f"[{inner}]"
        else:
            return type_obj.get("name", "Unknown")

    def list_query_fields(self, category: Optional[str] = None) -> Dict[str, Any]:
        """List all available GraphQL query root fields.

        Args:
            category: Optional keyword filter (e.g., 'phishing', 'training', 'user').

        Returns:
            Dictionary with list of available query fields.
        """
        if not self.schema:
            return {"error": "No schema loaded"}

        # Handle both schema formats
        if "__schema" in self.schema:
            types = self.schema.get("__schema", {}).get("types", [])
        else:
            types = self.schema.get("data", {}).get("__schema", {}).get("types", [])

        # Find the Query type
        query_type = next((t for t in types if t.get("name") == "Query"), None)
        if not query_type or not query_type.get("fields"):
            return {"error": "Query type not found in schema"}

        fields = query_type["fields"]

        # Filter by category if provided
        if category:
            category_lower = category.lower()
            fields = [f for f in fields if category_lower in f.get("name", "").lower()]

        # Format the results
        field_list = []
        for field in fields:
            args = field.get("args", [])
            has_args = len(args) > 0

            field_info = {
                "name": field.get("name"),
                "description": field.get("description") or "No description",
                "has_arguments": has_args,
                "argument_count": len(args)
            }

            # Add argument details if requested
            if has_args and len(args) <= 5:  # Only show args for simple queries
                field_info["arguments"] = [
                    {
                        "name": arg.get("name"),
                        "type": self._format_type(arg.get("type", {})),
                        "required": arg.get("type", {}).get("kind") == "NON_NULL"
                    }
                    for arg in args
                ]

            field_list.append(field_info)

        return {
            "success": True,
            "total_fields": len(query_type["fields"]),
            "filtered_fields": len(field_list),
            "category_filter": category,
            "fields": field_list[:30],  # Limit to 30 for readability
            "note": f"Showing first 30 of {len(field_list)} fields" if len(field_list) > 30 else None
        }

    def get_query_field_info(self, field_name: str) -> Dict[str, Any]:
        """Get detailed information about a specific query root field including arguments.

        Args:
            field_name: Name of the query field (e.g., 'users', 'phishingCampaigns').

        Returns:
            Dictionary with field information including arguments.
        """
        if not self.schema:
            return {"error": "No schema loaded"}

        # Handle both schema formats
        if "__schema" in self.schema:
            types = self.schema.get("__schema", {}).get("types", [])
        else:
            types = self.schema.get("data", {}).get("__schema", {}).get("types", [])

        # Find the Query type
        query_type = next((t for t in types if t.get("name") == "Query"), None)
        if not query_type or not query_type.get("fields"):
            return {"error": "Query type not found in schema"}

        # Find the specific field
        field = next((f for f in query_type["fields"] if f.get("name") == field_name), None)
        if not field:
            # Suggest similar field names (only if verbose errors enabled - SECURITY FIX: L2)
            if self.verbose_errors:
                similar = [f.get("name") for f in query_type["fields"] if field_name.lower() in f.get("name", "").lower()][:5]
                return {
                    "success": False,
                    "error": f"Query field '{field_name}' not found",
                    "suggestions": similar if similar else ["Try list_query_fields() to see all available fields"]
                }
            else:
                return {
                    "success": False,
                    "error": f"Query field '{field_name}' not found"
                }

        # Format arguments
        args = field.get("args", [])
        arg_list = []
        for arg in args:
            arg_type = arg.get("type", {})
            type_str = self._format_type(arg_type)
            is_required = arg_type.get("kind") == "NON_NULL"

            arg_list.append({
                "name": arg.get("name"),
                "type": type_str,
                "required": is_required,
                "description": arg.get("description") or "No description",
                "default_value": arg.get("defaultValue")
            })

        # Get return type
        return_type = self._format_type(field.get("type", {}))

        return {
            "success": True,
            "field_name": field_name,
            "description": field.get("description") or "No description",
            "return_type": return_type,
            "argument_count": len(args),
            "arguments": arg_list,
            "example_query": self._generate_example_query(field_name, arg_list)
        }

    def _generate_example_query(self, field_name: str, arguments: List[Dict[str, Any]]) -> str:
        """Generate an example query for a given field.

        Args:
            field_name: Name of the query field.
            arguments: List of argument dictionaries.

        Returns:
            Example query string.
        """
        # Identify required arguments
        required_args = [arg for arg in arguments if arg.get("required", False)]

        if not required_args:
            return f"query {{\n  {field_name} {{\n    # Add fields here\n  }}\n}}"

        # Generate variables and argument list
        var_definitions = []
        arg_values = []

        for arg in required_args:
            var_name = arg["name"]
            var_type = arg["type"]
            var_definitions.append(f"${var_name}: {var_type}")
            arg_values.append(f"{var_name}: ${var_name}")

        query = f"query({', '.join(var_definitions)}) {{\n"
        query += f"  {field_name}({', '.join(arg_values)}) {{\n"
        query += "    # Add fields here\n"
        query += "  }\n}"

        return query

    def search_types(self, keyword: str) -> Dict[str, Any]:
        """Search for GraphQL types by keyword.

        Args:
            keyword: Keyword to search for in type names.

        Returns:
            Dictionary with matching types.
        """
        if not self.schema:
            return {"error": "No schema loaded"}

        # Handle both schema formats
        if "__schema" in self.schema:
            types = self.schema.get("__schema", {}).get("types", [])
        else:
            types = self.schema.get("data", {}).get("__schema", {}).get("types", [])

        keyword_lower = keyword.lower()

        # Filter types by keyword
        matching_types = [
            t for t in types
            if keyword_lower in t.get("name", "").lower()
            and not t.get("name", "").startswith("__")  # Exclude internal types
        ]

        # Format results
        type_list = []
        for t in matching_types[:20]:  # Limit to 20 results
            type_name = t.get("name")
            type_kind = t.get("kind")
            field_count = len(t.get("fields", []))

            type_info = {
                "name": type_name,
                "kind": type_kind,
                "description": t.get("description") or "No description"
            }

            if type_kind == "OBJECT":
                type_info["field_count"] = field_count
            elif type_kind == "ENUM":
                enum_values = t.get("enumValues", [])
                type_info["value_count"] = len(enum_values)

            type_list.append(type_info)

        return {
            "success": True,
            "keyword": keyword,
            "total_matches": len(matching_types),
            "showing": len(type_list),
            "types": type_list,
            "note": f"Found {len(matching_types)} types matching '{keyword}'" if matching_types else f"No types matching '{keyword}' found"
        }

    def get_enum_values(self, enum_name: str) -> Dict[str, Any]:
        """Get all possible values for an enum type.

        Args:
            enum_name: Name of the enum type (e.g., 'UserStatus', 'EnrollmentStatus').

        Returns:
            Dictionary with enum values.
        """
        if not self.schema:
            return {"error": "No schema loaded"}

        # Handle both schema formats
        if "__schema" in self.schema:
            types = self.schema.get("__schema", {}).get("types", [])
        else:
            types = self.schema.get("data", {}).get("__schema", {}).get("types", [])

        # Find the enum type
        enum_type = next((t for t in types if t.get("name") == enum_name), None)

        if not enum_type:
            # Suggest similar enum names (only if verbose errors enabled - SECURITY FIX: L2)
            if self.verbose_errors:
                similar = [t.get("name") for t in types if enum_name.lower() in t.get("name", "").lower() and t.get("kind") == "ENUM"][:5]
                return {
                    "success": False,
                    "error": f"Enum type '{enum_name}' not found",
                    "suggestions": similar if similar else ["Try search_types() to find enum types"]
                }
            else:
                return {
                    "success": False,
                    "error": f"Enum type '{enum_name}' not found"
                }

        if enum_type.get("kind") != "ENUM":
            return {
                "success": False,
                "error": f"Type '{enum_name}' is not an enum (it's a {enum_type.get('kind')})"
            }

        # Get enum values
        enum_values = enum_type.get("enumValues", [])
        value_list = [
            {
                "name": val.get("name"),
                "description": val.get("description") or "No description",
                "deprecated": val.get("isDeprecated", False)
            }
            for val in enum_values
        ]

        return {
            "success": True,
            "enum_name": enum_name,
            "description": enum_type.get("description") or "No description",
            "value_count": len(value_list),
            "values": value_list
        }
