"""Query library for KnowBe4 GraphQL MCP Server.

This package provides organized access to pre-optimized GraphQL queries.
Queries are organized by functional domain for easy discovery and maintenance.
"""

from .query_registry import QueryRegistry
from .query_cache import QueryCache

__all__ = ["QueryRegistry", "QueryCache"]
