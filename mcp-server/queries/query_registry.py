"""Centralized query registry for KnowBe4 GraphQL queries.

This registry provides unified access to all pre-optimized queries,
regardless of which legacy module they're currently defined in.

Week 2 Refactoring:
- Consolidates access to queries from query_library, extended_queries,
  advanced_queries, and comprehensive_queries
- Provides clean API for query discovery and retrieval
- Sets up infrastructure for future domain-based organization
"""

from typing import Dict, List, Any, Optional
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from query_library import QueryLibrary
from extended_queries import ExtendedQueries
from advanced_queries import AdvancedQueries
from comprehensive_queries import ComprehensiveQueries


class QueryRegistry:
    """Centralized registry for all GraphQL queries.

    Provides unified access to queries from all legacy modules
    and will eventually serve as the single source of truth
    for query management.
    """

    def __init__(self):
        """Initialize query registry."""
        self._query_sources = [
            QueryLibrary,
            ExtendedQueries,
            AdvancedQueries,
            ComprehensiveQueries
        ]
        self._cache = {}
        self._build_query_index()

    def _build_query_index(self) -> None:
        """Build index of all available queries."""
        self._cache = {}

        for source in self._query_sources:
            # Get all uppercase attributes (query constants)
            for attr_name in dir(source):
                if attr_name.isupper() and not attr_name.startswith('_'):
                    query = getattr(source, attr_name, None)
                    if query and isinstance(query, str) and 'query' in query.lower():
                        self._cache[attr_name] = query

    def get_query(self, query_name: str) -> Optional[str]:
        """Get a query by name.

        Args:
            query_name: Name of the query (e.g., 'TENANT_INFO').

        Returns:
            Query string or None if not found.
        """
        # Check cache first
        if query_name in self._cache:
            return self._cache[query_name]

        # Fall back to checking each source (for queries added after init)
        for source in self._query_sources:
            if hasattr(source, query_name):
                query = getattr(source, query_name)
                if isinstance(query, str):
                    self._cache[query_name] = query
                    return query

            # Check if source has get_query method
            if hasattr(source, 'get_query'):
                query = source.get_query(query_name)
                if query:
                    self._cache[query_name] = query
                    return query

        return None

    def list_all_queries(self) -> List[str]:
        """List all available query names.

        Returns:
            List of query names.
        """
        return sorted(self._cache.keys())

    def list_queries_by_category(self) -> Dict[str, List[str]]:
        """List queries organized by category.

        Returns:
            Dictionary mapping category names to lists of query names.
        """
        # Use QueryLibrary's existing categorization
        return QueryLibrary.list_queries()

    def get_query_description(self, query_name: str) -> str:
        """Get human-readable description of a query.

        Args:
            query_name: Name of the query.

        Returns:
            Description string.
        """
        # Use QueryLibrary's descriptions
        return QueryLibrary.get_query_description(query_name)

    def search_queries(self, keyword: str) -> List[str]:
        """Search for queries by keyword in name.

        Args:
            keyword: Keyword to search for.

        Returns:
            List of matching query names.
        """
        keyword_lower = keyword.lower()
        return [
            name for name in self._cache.keys()
            if keyword_lower in name.lower()
        ]

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics.

        Returns:
            Dictionary with registry stats.
        """
        categories = self.list_queries_by_category()

        return {
            "total_queries": len(self._cache),
            "total_categories": len(categories),
            "queries_per_category": {
                cat: len(queries)
                for cat, queries in categories.items()
            },
            "sources": [cls.__name__ for cls in self._query_sources]
        }

    def validate_query(self, query_name: str) -> Dict[str, Any]:
        """Validate that a query exists and get metadata.

        Args:
            query_name: Name of the query to validate.

        Returns:
            Validation result with metadata.
        """
        query = self.get_query(query_name)

        if not query:
            return {
                "valid": False,
                "query_name": query_name,
                "error": f"Query '{query_name}' not found in registry"
            }

        # Check if query requires variables
        requires_variables = '$' in query
        variable_names = []

        if requires_variables:
            import re
            # Extract variable names like $userId, $campaignId, etc.
            variable_names = list(set(re.findall(r'\$(\w+)', query)))

        return {
            "valid": True,
            "query_name": query_name,
            "requires_variables": requires_variables,
            "variable_names": variable_names,
            "query_length": len(query),
            "line_count": query.count('\n') + 1,
            "description": self.get_query_description(query_name)
        }


# Create singleton instance
_registry_instance: Optional[QueryRegistry] = None


def get_registry() -> QueryRegistry:
    """Get the singleton QueryRegistry instance.

    Returns:
        The global QueryRegistry instance.
    """
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = QueryRegistry()
    return _registry_instance
