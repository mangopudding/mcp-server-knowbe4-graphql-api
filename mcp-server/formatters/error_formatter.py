"""Error message enhancement utilities.

Week 3 Refactoring:
- Extracted from main.py lines 1169-1262
- Provides actionable error recovery guidance for GraphQL query failures
"""

from typing import Dict, Any, Optional


def enhance_error_message(error: str, query_name: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Provide actionable error recovery guidance.

    Args:
        error: The error message.
        query_name: Name of the query that failed.
        variables: Variables used in the query.

    Returns:
        Enhanced error message with recovery suggestions.
    """
    # Common error patterns
    if "PII field" in error or "blocked field" in error.lower():
        return {
            "error": error,
            "error_type": "pii_blocked",
            "reason": "The query includes PII fields that are blocked by default for privacy",
            "solution": "Enable PII mode with: set_pii_mode(enabled=True)",
            "alternative": "Or use a query that doesn't require PII fields",
            "related_queries": ["ALL_ACTIVE_USERS", "HIGH_RISK_USERS"],
            "security_note": "Enabling PII mode allows access to sensitive fields like email, phone, address"
        }

    if "not found" in error.lower() or "invalid" in error.lower() or "does not exist" in error.lower():
        return {
            "error": error,
            "error_type": "resource_not_found",
            "reason": f"The {query_name} query couldn't find that resource",
            "solution": "First list available resources, then use their ID",
            "workflow": [
                "1. Call ACTIVE_TRAINING_CAMPAIGNS to see available campaigns",
                "2. Find the campaign ID from the results",
                "3. Retry your query with the correct ID"
            ],
            "tip": "IDs must be exact - verify the ID exists before using it in queries"
        }

    if "rate limit" in error.lower() or "too many requests" in error.lower():
        return {
            "error": error,
            "error_type": "rate_limited",
            "reason": "You've hit the rate limit (100 queries per 60 seconds)",
            "solution": "Wait 60 seconds or use cached queries",
            "immediate_action": "Use get_quick_query with use_cache=True to avoid hitting the API",
            "tip": "Cached queries return instantly without counting against rate limits"
        }

    if "query too large" in error.lower() or "size limit" in error.lower():
        return {
            "error": error,
            "error_type": "query_size_exceeded",
            "reason": "Query exceeds 100KB size limit",
            "solution": "Reduce query size by requesting fewer fields or using pagination",
            "alternatives": [
                "Request only essential fields instead of all fields",
                "Use pre-optimized queries which are already size-optimized",
                "Break the request into multiple smaller queries"
            ]
        }

    if "mutation" in error.lower() or "not allowed" in error.lower():
        return {
            "error": error,
            "error_type": "mutation_blocked",
            "reason": "This server only allows read-only queries - mutations are blocked",
            "solution": "Use the KnowBe4 API directly or web interface for write operations",
            "security_note": "Mutations are blocked by design for safety"
        }

    if "timeout" in error.lower() or "timed out" in error.lower():
        return {
            "error": error,
            "error_type": "timeout",
            "reason": "Query took too long to execute",
            "solution": "Simplify the query or use pre-optimized queries",
            "alternatives": [
                "Use get_quick_query with a pre-optimized query",
                "Reduce the number of fields requested",
                "Add pagination limits (per: 50 instead of per: 500)"
            ]
        }

    # Default enhanced error
    return {
        "error": error,
        "error_type": "unknown",
        "support": "Check docs/QUERY_LIBRARY_USAGE.md for query examples",
        "alternative": "Try using discover_queries() to find related queries",
        "debug_info": {
            "query": query_name,
            "had_variables": variables is not None
        }
    }
