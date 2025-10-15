# Query Library Reference

**Version:** 1.0.0

**Release Date:** 2025-10-14

**Author:** Simon Tin-Yul Kok

Complete guide to pre-optimized GraphQL queries and caching for the MCP Server for KnowBe4 GraphQL API.

## Overview

The MCP Server for KnowBe4 GraphQL API includes a **Query Library** with **92+ pre-optimized queries** and automatic caching for faster responses.

## Features

### 1. Pre-Optimized Queries
**92+ ready-to-use queries** organized by 27 categories:
- Account & Tenant Information
- User Management (expanded with custom fields, risk filtering)
- Phishing Campaigns (campaigns, runs, recipients, results)
- Training Campaigns (all statuses, completion tracking)
- Enrollments (all statuses, filtering)
- Groups & Organizations (all types, risk scores)
- Risk Scores & Metrics (history, comparisons, benchmarks)
- Audit Logs (all types, user activity)
- Notification Templates (3 queries)
- Callback Phishing/Vishing (3 queries)
- Campaign Recipients & Results (3 queries)
- Template Management (6 queries)
- Assessment & Testing (2 queries)
- Second Chance Detailed (5 queries)
- Reporting & Analytics (2 queries)
- LDAP Sync Detailed (2 queries)
- Email Configuration (2 queries)
- User Activity & Timeline (2 queries)
- Physical Security (USB, QR campaigns)
- Advanced Risk Analysis (2 queries)
- Environment & Settings (4 queries)
- Domains & Configuration
- Policies & Compliance
- Store & Licensing

### 2. Automatic Caching
- 5-minute default cache for frequently accessed data
- Automatic cache invalidation
- Reduces API calls and improves response time
- Cache statistics available via `get_server_status`

### 3. Quick Query Tool
New `get_quick_query` tool for instant access to optimized queries

## New MCP Tools

### `get_quick_query(query_name, variables=None, use_cache=True)`

Execute pre-optimized queries by name.

**Examples:**

```python
# Get tenant information (cached)
get_quick_query(query_name="TENANT_INFO")

# Get high-risk users (cached)
get_quick_query(query_name="HIGH_RISK_USERS")

# Find a user (parameterized, not cached)
get_quick_query(
    query_name="FIND_USER_TEMPLATE",
    variables={"searchTerm": "John"}
)

# Get user details
get_quick_query(
    query_name="USER_DETAILS_TEMPLATE",
    variables={"userId": "123"}
)

# Bypass cache for fresh data
get_quick_query(
    query_name="TENANT_INFO",
    use_cache=False
)
```

**Response Format:**
```json
{
  "success": true,
  "data": { /* GraphQL response */ },
  "cached": false,
  "query_name": "TENANT_INFO"
}
```

### `list_quick_queries()`

List all available quick queries with descriptions.

**Response:**
```json
{
  "success": true,
  "categories": {
    "Account & Tenant": [
      {
        "name": "TENANT_INFO",
        "description": "Get comprehensive tenant/account information"
      },
      {
        "name": "SECURITY_SETTINGS",
        "description": "Get account security settings"
      }
    ],
    "User Management": [
      {
        "name": "ACTIVE_USER_COUNT",
        "description": "Get count of active users"
      },
      /* ... more queries ... */
    ]
  },
  "total_queries": 92
}

**Note:** The complete list includes 92+ queries across 27 categories. Use `list_quick_queries()` to see all available queries.
```

### `clear_cache(query_name=None)`

Clear the query cache.

**Examples:**
```python
# Clear all cache
clear_cache()

# Clear specific query cache
clear_cache(query_name="TENANT_INFO")
```

**Response:**
```json
{
  "success": true,
  "message": "All cache cleared",
  "cache_stats": {
    "total_entries": 0,
    "active_entries": 0,
    "expired_entries": 0
  }
}
```

## Available Quick Queries

### Account & Tenant

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `TENANT_INFO` | Get comprehensive tenant/account information | No |
| `SECURITY_SETTINGS` | Get account security settings | No |

### User Management

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `ACTIVE_USER_COUNT` | Get count of active users | No |
| `ALL_ACTIVE_USERS` | List all active users (up to 100) | No |
| `HIGH_RISK_USERS` | List users with highest risk scores | No |
| `FIND_USER_TEMPLATE` | Find users by search term | Yes: `searchTerm` |
| `USER_DETAILS_TEMPLATE` | Get detailed user information | Yes: `userId` |

### Phishing Campaigns

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `ACTIVE_PHISHING_CAMPAIGNS` | List all active phishing campaigns | No |

### Training Campaigns

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `ACTIVE_TRAINING_CAMPAIGNS` | List all active training campaigns | No |
| `LOW_COMPLETION_TRAINING` | List active training with completion stats | No |

### Enrollments

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `INCOMPLETE_ENROLLMENTS_TEMPLATE` | Get incomplete enrollments for campaign | Yes: `campaignId` |
| `USER_ENROLLMENTS_TEMPLATE` | Get all enrollments for a user | Yes: `userId` |

### Groups

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `ALL_GROUPS` | List all groups | No |
| `GROUPS_WITH_RISK_SCORES` | List groups with risk score data | No |

### Risk Scores

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `ORGANIZATION_RISK_SCORE` | Get organization-wide risk metrics | No |
| `INDUSTRY_BENCHMARKS` | Compare risk scores to industry benchmarks | No |

### Audit

| Query Name | Description | Variables Required |
|------------|-------------|-------------------|
| `RECENT_AUDIT_LOGS` | Get recent audit log entries (last 7 days) | No |

## Usage in Claude Desktop

### Quick Queries
Instead of writing full GraphQL queries, use the quick query tool:

**Before:**
```
User: "Show me all high-risk users"
Claude: *writes and executes full GraphQL query*
Response time: 2-3 seconds
```

**After:**
```
User: "Show me all high-risk users"
Claude: *uses get_quick_query("HIGH_RISK_USERS")*
Response time: <1 second (cached after first run)
```

### Example Conversations

**Get Tenant Info:**
```
User: "What's my KnowBe4 tenant information?"
Claude uses: get_quick_query(query_name="TENANT_INFO")
```

**Find High-Risk Users:**
```
User: "Who are my highest risk users?"
Claude uses: get_quick_query(query_name="HIGH_RISK_USERS")
```

**Search for User:**
```
User: "Find users named John"
Claude uses: get_quick_query(
    query_name="FIND_USER_TEMPLATE",
    variables={"searchTerm": "John"}
)
```

**Check Training Completion:**
```
User: "Show me training campaigns with low completion rates"
Claude uses: get_quick_query(query_name="LOW_COMPLETION_TRAINING")
```

## Performance Benefits

### Cache Hit Rates
| Query Type | First Run | Subsequent Runs (within 5 min) |
|------------|-----------|--------------------------------|
| TENANT_INFO | 1-2s | <100ms (cached) |
| HIGH_RISK_USERS | 2-3s | <100ms (cached) |
| ALL_GROUPS | 1-2s | <100ms (cached) |

### Cache Strategy
- **Cached (5 minutes):** Non-parameterized queries (TENANT_INFO, ALL_GROUPS, etc.)
- **Not Cached:** Parameterized queries (user searches, specific IDs)
- **Automatic Invalidation:** Cache expires after 5 minutes

### When to Clear Cache
```python
# After making changes via KnowBe4 UI
clear_cache(query_name="ALL_USERS")

# After bulk user import
clear_cache()  # Clear all

# Before critical reports
get_quick_query(query_name="TENANT_INFO", use_cache=False)
```

## Custom GraphQL Queries

You can still use the original `query_graphql` tool for custom queries:

```python
query_graphql(
    query="""
    query CustomQuery {
      users(per: 5) {
        nodes {
          id
          customField
        }
      }
    }
    """
)
```

## Best Practices

### 1. Use Quick Queries When Available
```python
# Good
get_quick_query(query_name="TENANT_INFO")

# Less optimal
query_graphql(query="query { account { ... } }")
```

### 2. Check Available Queries
```python
# See what's available
list_quick_queries()
```

### 3. Leverage Caching
```python
# First call - fetches from API
get_quick_query(query_name="TENANT_INFO")

# Second call within 5 min - instant from cache
get_quick_query(query_name="TENANT_INFO")
```

### 4. Monitor Cache Stats
```python
get_server_status()  # Includes cache_stats
```

### 5. Clear Cache When Needed
```python
# After bulk updates
clear_cache()

# Before time-sensitive queries
get_quick_query(query_name="TENANT_INFO", use_cache=False)
```

## Troubleshooting

### Query Not Found
```json
{
  "success": false,
  "error": "Query 'INVALID_NAME' not found",
  "available_categories": { /* all queries */ }
}
```

**Solution:** Use `list_quick_queries()` to see available queries

### Cache Not Working
**Check cache stats:**
```python
get_server_status()
# Look at cache_stats field
```

**Clear and retry:**
```python
clear_cache()
get_quick_query(query_name="TENANT_INFO")
```

### Stale Data
**Force fresh data:**
```python
get_quick_query(query_name="TENANT_INFO", use_cache=False)
```

Or clear cache:
```python
clear_cache(query_name="TENANT_INFO")
get_quick_query(query_name="TENANT_INFO")
```

## Technical Details

### Cache Implementation
- **Type:** In-memory dictionary
- **TTL:** 300 seconds (5 minutes) default
- **Key Format:** `{query_name}:{variables}`
- **Expiration:** Automatic on TTL
- **Storage:** RAM (cleared on server restart)

### Query Library Location
- File: `query_library.py`
- Classes: `QueryLibrary`, `QueryCache`
- Queries: Class attributes (uppercase)

### Adding Custom Queries
Edit `query_library.py`:
```python
class QueryLibrary:
    MY_CUSTOM_QUERY = """
    query MyQuery {
      # your query here
    }
    """
```

Then update `list_queries()` and `get_query_description()` methods.

---

## Complete Query Examples

### Account & Tenant Information

#### Get Tenant Information
```graphql
query GetTenantInfo {
  account {
    id
    displayName
    companyName
    allowedDomains { name isPrimary verificationStatus }
    timeZone
    createdAt
    allUserCount
    standardUserCount
    latestRiskScore
    phishPronePercentage
    percentageUsersPhished
    percentageUsersTrained
    phishingCampaignRunCount
    trainingCampaignCount
  }
}
```

#### Get Security Settings
```graphql
query GetAccountSecuritySettings {
  account {
    id
    displayName
    forceMfa
    samlEnabled
    ldapEnabled
    apiEnabled
    accountAdminTimeout
    userTimeout
    minimumPasswordLength
    ssoBypass
    allowUsersToSignup
  }
}
```

### User Management

#### List All Active Users
```graphql
query GetAllActiveUsers {
  users(status: ACTIVE, per: 100) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      jobTitle
      department
      location
      status
      currentRiskScore
      groups { nodes { id name } }
    }
  }
}
```

####  High-Risk Users
```graphql
query GetHighRiskUsers {
  users(sortBy: CURRENT_RISK_SCORE, sortDirection: DESC, per: 50) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      department
      currentRiskScore
      phishPronePercentage
    }
  }
}
```

#### Find User by Search Term
```graphql
query FindUser($searchTerm: String!) {
  users(search: $searchTerm, per: 20) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      jobTitle
      department
      currentRiskScore
      status
    }
  }
}
```

### Phishing & Training Campaigns

#### Active Phishing Campaigns
```graphql
query GetActivePhishingCampaigns {
  phishingCampaigns {
    nodes {
      id
      name
      active
      campaignType
      isRecurring
      frequencyPeriod
      nextRun
      lastRunDate
      phishingCampaignRunCount
    }
  }
}
```

#### Active Training Campaigns
```graphql
query GetActiveTrainingCampaigns {
  trainingCampaigns {
    nodes {
      id
      name
      active
      status
      startsAt
      endsAt
      totalUsers
      percentComplete
      type
    }
  }
}
```

### Groups & Risk Scores

#### Groups with Risk Scores
```graphql
query GetGroupsWithRiskScores {
  groups(per: 100) {
    nodes {
      id
      name
      memberCount
      currentRiskScore
      phishPronePercentage
      status
    }
  }
}
```

#### Organization Risk Score
```graphql
query GetOrganizationRiskScore {
  account {
    latestRiskScore
    phishPronePercentage
    percentageUsersPhished
    percentageUsersTrained
  }
}
```

## Performance Optimization Tips

### 1. Use Pagination Wisely
- Always specify `per` parameter (max 100)
- Use `page` for subsequent pages

### 2. Limit Field Selection
- Only request needed fields
- Avoid nested objects unless necessary

### 3. Use Filters and Sorting
- Use `status`, `filter`, or `search` to reduce results
- Use `sortBy` and `sortDirection` for relevance

### 4. Cache Common Queries
- Account info changes infrequently
- Template lists are static
- Group lists are semi-static

### 5. Batch Related Queries
Use aliases to fetch multiple datasets:
```graphql
query BatchQuery {
  activePhishing: phishingCampaigns(filter: ACTIVE) { nodes { id name } }
  activeTraining: trainingCampaigns(filter: ACTIVE) { nodes { id name } }
  accountInfo: account { displayName latestRiskScore }
}
```

## Query Response Time Guidelines

- **Fast (<1s)**: Account info, single lookups
- **Medium (1-3s)**: Lists <100 items, filtered queries
- **Slower (3-5s)**: Large user lists, 100+ enrollments
- **Slow (5s+)**: Audit logs with dates, complex nested queries

**Optimization Strategy:**
1. Start with narrow filters
2. Request only essential fields
3. Paginate large result sets
4. Cache static data
5. Batch related queries

## See Also

- [README.md](/README.md) - Server documentation
- [ANALYZING_LOGS.md](ANALYZING_LOGS.md) - Log analysis and improvement guide
- [CLAUDE.md](/CLAUDE.md) - Architecture and technical details
