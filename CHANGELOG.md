# Changelog

**Version:** 1.0.0

**Release Date:** 2025-10-14

**Author:** Simon Tin-Yul Kok

All notable changes to the MCP Server for KnowBe4 GraphQL API project are documented here.

---

## [1.0.0] - 2025-10-14

### Initial Release

A security-focused MCP Server for KnowBe4 GraphQL API providing read-only access for Claude Desktop.

#### Core Features
- **Read-only GraphQL MCP server** for KnowBe4 API integration
- **92+ pre-optimized queries** with automatic caching (5-minute TTL)
- **Smart query routing** with pattern matching for common questions
- **Query discovery tools** for interactive clarification of vague requests
- **Auto-approval configuration** for Claude Desktop (`alwaysAllow` setting)
- **Comprehensive security controls:**
  - PII field filtering (14 sensitive field types blocked by default)
  - Mutation blocking (read-only enforcement)
  - Rate limiting (100 queries/60 seconds with sliding window)
  - Query size limits (100KB max, 150 lines max)
  - Multi-strategy PII detection (regex, word boundaries, aliases)

#### Logging & Compliance
- **Audit logging** (SOC 2 / ISO 27001 ready)
  - JSON Lines format for SIEM integration
  - SHA-256 hashing for sensitive data
  - Query hashes, response hashes, execution duration
  - Immediate write-to-disk for real-time monitoring
- **Conversation logging** (optional, disabled by default)
  - User interaction tracking for improvement analysis
  - Tool call logging with parameter hashing
  - Cache hit/miss analytics

#### MCP Tools
- `query_graphql` - Execute custom read-only GraphQL queries
- `get_quick_query` - Execute pre-optimized queries (faster, cached)
- `list_quick_queries` - List all available pre-optimized queries
- `discover_queries` - Interactive query discovery with clarifying questions
- `suggest_query_for_question` - Automatic query suggestion (86% success rate)
- `get_schema_info` - Schema metadata and security settings
- `get_schema_type_info` - Discover correct field names for GraphQL types
- `list_available_queries` - Browse all 94 root query fields
- `get_server_status` - Server health, configuration, and cache stats
- `set_pii_mode` - Toggle PII field access
- `add_blocked_field` / `remove_blocked_field` - Custom field blocking
- `clear_cache` - Clear query cache (all or specific)

#### Performance
- Query caching with configurable TTL
- Cache warming on startup (5 common queries pre-executed)
- First query latency: <100ms (cached), 1-2s (uncached)
- Deterministic cache keys for consistent behavior

#### Testing & Quality
- **248 test cases** with 100% pass rate
- **82%+ code coverage** (security features: 100%)
- **Type hints** throughout codebase (mypy compliant)
- **Google-style docstrings** (pydocstyle compliant)
- **Centralized logging** with correlation IDs

#### Documentation
- Comprehensive setup and usage guides
- Security review and compliance documentation
- Field reference and query library guides
- Testing and development best practices

#### Regional Support
- United States: `https://training.knowbe4.com/graphql`
- Europe: `https://eu.knowbe4.com/graphql`
- Canada: `https://ca.knowbe4.com/graphql`
- United Kingdom: `https://uk.knowbe4.com/graphql`
- Germany: `https://de.knowbe4.com/graphql`

#### Technical Implementation
- **ClientTimeout Fix:** Resolved compatibility issue with aiohttp 3.13.0
  - Uses simple numeric timeout instead of ClientTimeout object for gql 4.0.0 compatibility
  - Downgraded aiohttp to 3.10.11 for Python 3.13 stability
- **Configuration:** Complete Claude Desktop integration with auto-approval examples
  - Both specific tool list and wildcard `["*"]` options documented
  - Safe for read-only operations (no dangerous actions)

---

## Version Format

This project follows [Semantic Versioning](https://semver.org/):
- **MAJOR** version for incompatible API changes
- **MINOR** version for new functionality in a backwards compatible manner
- **PATCH** version for backwards compatible bug fixes

## Categories

- **Added** - New features
- **Changed** - Changes in existing functionality
- **Deprecated** - Soon-to-be removed features
- **Removed** - Removed features
- **Fixed** - Bug fixes
- **Security** - Security improvements
- **Documentation** - Documentation updates
