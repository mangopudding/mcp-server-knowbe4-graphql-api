# Logs Directory

**Version:** 1.0.0
**Release Date:** 2025-10-14
**Author:** Simon Tin-Yul Kok

This directory contains runtime logs for the KnowBe4 GraphQL MCP Server.

## Structure

```
logs/
├── audit/               # Compliance and security audit logs
│   └── audit_YYYYMMDD.jsonl
└── conversation/        # User interaction logs for improvement analysis
    └── conversations_YYYYMMDD.jsonl
```

## Log Files

**⚠️ IMPORTANT:** All `.jsonl` log files in this directory are automatically ignored by git and will NOT be committed to the repository.

### Audit Logs (`audit/`)
- **Purpose:** Compliance, security audits, SIEM integration
- **Format:** JSON Lines (one JSON object per line)
- **Contains:** Query hashes, response hashes, security events, PII mode tracking
- **Compliance:** SOC 2, ISO 27001 ready

### Conversation Logs (`conversation/`)
- **Purpose:** Performance analysis, feature improvements, UX optimization
- **Format:** JSON Lines (one JSON object per line)
- **Contains:** User questions, processing steps, tool calls, cache analytics
- **Use:** See [docs/ANALYZING_LOGS.md](/docs/ANALYZING_LOGS.md) for analysis guide

## Configuration

Log locations can be configured via environment variables:

```bash
# Default (relative to project root)
AUDIT_LOG_DIR=logs/audit
CONVERSATION_LOG_DIR=logs/conversation

# Production (absolute paths)
AUDIT_LOG_DIR=/var/log/knowbe4/audit
CONVERSATION_LOG_DIR=/var/log/knowbe4/conversation
```

## Privacy

All logs use SHA-256 hashing for sensitive data to protect privacy while maintaining audit trails.

## Retention

Log files are named by date (`YYYYMMDD`) and can be rotated/archived as needed. Consider implementing log rotation for production environments.
