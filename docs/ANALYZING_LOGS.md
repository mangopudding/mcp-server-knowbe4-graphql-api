# Analyzing Conversation Logs for MCP Server Improvements

**Version:** 1.0.0

**Release Date:** 2025-10-14

**Author:** Simon Tin-Yul Kok

This guide explains how to use the conversation logs to make data-driven improvements to the MCP Server for KnowBe4 GraphQL API.

## Log Locations

**Conversation Logs:**
- Default: `logs/conversation/conversations_YYYYMMDD.jsonl` (relative to project root)
- Configurable via `CONVERSATION_LOG_DIR` environment variable

**Audit Logs (Compliance):**
- Default: `logs/audit/audit_YYYYMMDD.jsonl` (relative to project root)
- Configurable via `AUDIT_LOG_DIR` environment variable

**Important:** All logs are written immediately (synchronously) to disk after each operation. The server uses `.env` configuration for custom paths, with fallback to the default `logs/` directory structure.

## Log Structure

Each conversation log entry contains:

```json
{
  "conversation_id": "uuid",
  "session_id": "session-id",
  "started_at": "ISO-8601 timestamp",
  "completed_at": "ISO-8601 timestamp",
  "user_question": "original user question",
  "user_question_hash": "SHA-256 hash",
  "processing_steps": [
    {
      "event_type": "user_question|tool_call|processing_step|response|error",
      "timestamp": "ISO-8601",
      "content": {},
      "duration_ms": 123.45,
      "metadata": {}
    }
  ],
  "final_response": {
    "response_hash": "SHA-256 hash",
    "response_size_bytes": 1234,
    "response_preview": "preview text (500 chars max)",
    "response_full": {"complete": "response object"}
  },
  "total_duration_ms": 456.78,
  "success": true|false,
  "error": "error message if failed",
  "step_count": 5
}
```

## Analysis Use Cases

### 1. Identify Common User Questions

**Goal:** Find the most frequently asked questions to optimize or pre-build responses.

```bash
# Extract and count unique user questions
jq -r '.user_question' logs/conversation/*.jsonl | \
  sort | uniq -c | sort -rn | head -20
```

**Action:** Create pre-optimized queries for top questions in `query_library.py`

### 2. Analyze Query Performance

**Goal:** Find slow queries that need optimization.

```bash
# Find conversations with duration > 1000ms
jq 'select(.total_duration_ms > 1000) | {
  question: .user_question,
  duration: .total_duration_ms,
  steps: .step_count
}' logs/conversation/*.jsonl
```

**Action:**
- Add slow queries to the quick query library
- Optimize query structure
- Increase cache TTL for frequently repeated queries

### 3. Track Cache Effectiveness

**Goal:** Measure cache hit rate to optimize caching strategy.

```bash
# Count cache hits vs misses
jq -r '.processing_steps[] |
  select(.content.step_name == "cache_hit" or .content.step_name == "cache_miss") |
  .content.step_name' logs/conversation/*.jsonl | \
  sort | uniq -c
```

**Action:**
- Adjust cache TTL in `query_cache` (currently 300s)
- Add more queries to the quick query library
- Pre-warm cache for common queries

### 4. Identify Error Patterns

**Goal:** Find common errors to improve validation or documentation.

```bash
# List all errors with their context
jq 'select(.success == false) | {
  question: .user_question,
  error: .error,
  timestamp: .started_at
}' logs/conversation/*.jsonl
```

**Action:**
- Improve error messages
- Add validation earlier in the flow
- Update documentation for common mistakes
- Add helpful suggestions to error responses

### 5. Tool Usage Analytics

**Goal:** Understand which tools are most/least used.

```bash
# Count tool calls by tool name
jq -r '.processing_steps[] |
  select(.event_type == "tool_call") |
  .content.tool_name' logs/conversation/*.jsonl | \
  sort | uniq -c | sort -rn
```

**Action:**
- Deprecate unused tools
- Improve documentation for underused tools
- Create shortcuts for frequently used tool combinations

### 6. Response Time Breakdown

**Goal:** Identify which processing steps take the most time.

```bash
# Average duration by processing step
jq -r '.processing_steps[] |
  select(.duration_ms != null) |
  "\(.event_type),\(.content.step_name // .content.tool_name),\(.duration_ms)"' \
  logs/conversation/*.jsonl | \
  awk -F, '{sum[$2]+=$3; count[$2]++}
  END {for (step in sum) print step, sum[step]/count[step]}' | \
  sort -k2 -rn
```

**Action:**
- Optimize slow processing steps
- Add parallel processing where possible
- Consider adding progress indicators for long operations

### 7. Session Analysis

**Goal:** Understand user behavior patterns within sessions.

```bash
# Group conversations by session
jq -r '[.session_id, .started_at, .user_question] | @csv' \
  logs/conversation/*.jsonl | \
  sort
```

**Action:**
- Identify common workflows
- Create workflow-specific tools or shortcuts
- Improve context retention between queries

### 8. Daily/Hourly Usage Patterns

**Goal:** Understand when the server is most heavily used.

```bash
# Extract hour from timestamp and count
jq -r '.started_at | split("T")[1] | split(":")[0]' \
  logs/conversation/*.jsonl | \
  sort | uniq -c | sort -k2 -n
```

**Action:**
- Schedule maintenance during low-usage periods
- Pre-warm caches before peak hours
- Adjust resource allocation

## Python Analysis Script Example

For more complex analysis, use Python:

```python
#!/usr/bin/env python3
import json
from pathlib import Path
from collections import Counter, defaultdict

def analyze_logs(log_dir="logs/conversation"):
    log_path = Path(log_dir).expanduser()

    questions = []
    durations = []
    errors = []
    tool_calls = Counter()
    cache_stats = Counter()

    for log_file in log_path.glob("*.jsonl"):
        with open(log_file) as f:
            for line in f:
                entry = json.loads(line)

                # Collect data
                questions.append(entry['user_question'])
                durations.append(entry['total_duration_ms'])

                if not entry['success']:
                    errors.append(entry.get('error'))

                for step in entry['processing_steps']:
                    if step['event_type'] == 'tool_call':
                        tool_calls[step['content']['tool_name']] += 1
                    elif step['event_type'] == 'processing_step':
                        step_name = step['content']['step_name']
                        if 'cache' in step_name:
                            cache_stats[step_name] += 1

    # Print analysis
    print("=== Conversation Log Analysis ===\n")

    print(f"Total conversations: {len(questions)}")
    print(f"Average duration: {sum(durations)/len(durations):.2f}ms")
    print(f"Error rate: {len(errors)/len(questions)*100:.1f}%\n")

    print("Top 10 Questions:")
    for q, count in Counter(questions).most_common(10):
        print(f"  {count:3d}x: {q[:70]}")

    print("\nTool Usage:")
    for tool, count in tool_calls.most_common():
        print(f"  {tool}: {count}")

    print("\nCache Statistics:")
    total_cache_ops = sum(cache_stats.values())
    if total_cache_ops > 0:
        hit_rate = cache_stats.get('cache_hit', 0) / total_cache_ops * 100
        print(f"  Cache hit rate: {hit_rate:.1f}%")
        for stat, count in cache_stats.items():
            print(f"  {stat}: {count}")

if __name__ == "__main__":
    analyze_logs()
```

## Recommended Monitoring Workflow

1. **Daily Review** (5 minutes)
   - Check error rate: `jq -r '.success' logs/conversation/*.jsonl | grep false | wc -l`
   - Review new error types
   - Check average response time

2. **Weekly Analysis** (30 minutes)
   - Run full log analysis script
   - Identify top 10 questions
   - Analyze cache hit rate
   - Review tool usage patterns

3. **Monthly Optimization** (2-4 hours)
   - Add new quick queries based on common questions
   - Optimize slow queries
   - Update documentation based on error patterns
   - Refactor underused or redundant tools
   - Adjust cache settings

## Privacy Considerations

All conversation logs include:
- **Full responses:** Complete response objects are stored for analysis (NEW)
- **Hashed data:** Query parameters are SHA-256 hashed for privacy
- **Preview text:** First 500 characters of responses (for quick viewing)
- **Questions:** Stored in plaintext for analysis

**IMPORTANT: Security & Privacy**
- **Full responses are stored unencrypted** in conversation logs for improvement analysis
- Responses may contain sensitive KnowBe4 data (user info, risk scores, etc.)
- **Do NOT commit log files to version control** (already in .gitignore)
- **Restrict log directory permissions** to authorized personnel only
- **Implement data retention policies** - purge logs after analysis period (e.g., 30-90 days)
- **Consider encryption at rest** for logs stored on shared systems
- **Comply with privacy regulations** (GDPR, CCPA, etc.) if logs contain personal data

**Best Practices:**
- Review logs regularly and purge old data
- Use absolute paths in `.env` to store logs in secure locations
- Set restrictive file permissions: `chmod 600 logs/conversation/*.jsonl`
- Consider additional encryption for long-term storage
- Document log access in your security audit trails

## Integration with SIEM/Analytics Tools

The JSONL format is compatible with:
- **Splunk:** Direct file monitoring
- **ELK Stack:** Logstash with JSON codec
- **CloudWatch:** CloudWatch Logs agent
- **Datadog:** Log forwarder
- **Grafana Loki:** Promtail with JSON pipeline

Example Promtail config:
```yaml
scrape_configs:
  - job_name: knowbe4-mcp-conversations
    static_configs:
      - targets:
          - localhost
        labels:
          job: mcp-conversations
          __path__: logs/conversation/*.jsonl
    pipeline_stages:
      - json:
          expressions:
            conversation_id: conversation_id
            duration: total_duration_ms
            success: success
            question: user_question
```

## Summary

Use conversation logs to:
1. Build better quick queries for common questions
2. Optimize slow operations
3. Improve cache hit rates
4. Reduce errors with better validation
5. Understand user workflows and needs
6. Make data-driven decisions about feature development

The logs provide complete visibility into the user experience, enabling continuous improvement of the MCP server.
