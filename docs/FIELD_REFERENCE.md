# KnowBe4 GraphQL Field Reference

**Version:** 1.0.0

**Release Date:** 2025-10-14

**Author:** Simon Tin-Yul Kok

Quick reference guide for common GraphQL types and their available fields, based on schema analysis.

## How to Use This Reference

**Before writing custom queries:**
1. Check if a pre-optimized query exists: `list_quick_queries()`
2. If not, use this reference OR `get_schema_type_info(type_name)` to find correct field names
3. Write your query using EXACT field names from schema

## Core Types

### Account
**Description:** Your KnowBe4 account/tenant

**Key Fields:**
- `id` (Int!)
- `displayName` (String!)
- `companyName` (String)
- `timeZone` (String)
- `allUserCount` (Int!)
- `standardUserCount` (Int!)
- `latestRiskScore` (Float)
- `phishPronePercentage` (String)
- `percentageUsersPhished` (String)
- `percentageUsersTrained` (String)
- `phishingCampaignRunCount` (Int)
- `trainingCampaignCount` (Int)
- `forceMfa` (Boolean)
- `samlEnabled` (Boolean)
- `ldapEnabled` (Boolean)
- `apiEnabled` (Boolean)

**Common Mistakes:**
- ❌ `name` → ✅ `displayName`
- ❌ `riskScore` → ✅ `latestRiskScore`

---

### User
**Description:** A user in your account

**Key Fields:**
- `id` (Int!)
- `firstName` (String)
- `lastName` (String)
- `employeeNumber` (String)
- `jobTitle` (String)
- `department` (String)
- `division` (String)
- `location` (String)
- `status` (UserStatus!) - ACTIVE, ARCHIVED, etc.
- `currentRiskScore` (Float)
- `phishPronePercentage` (Float)
- `admin` (Boolean)
- `archived` (Boolean)
- `archivedAt` (ISO8601DateTime)
- `customField1` through `customField4` (String)
- `customDate1`, `customDate2` (ISO8601Date)
- `currentSignInIp` (String)
- `createdAt` (ISO8601DateTime)

**Relations:**
- `groups` → GroupsCursor
- `securityRoles` → SecurityRolesCursor
- `apiTokens` → APITokensCursor

**Common Mistakes:**
- ❌ `email` → PII field (blocked by default)
- ❌ `phoneNumber` → PII field (blocked by default)
- ❌ `riskScore` → ✅ `currentRiskScore`

---

### PhishingCampaign
**Description:** A phishing simulation campaign

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `active` (Boolean!)
- `campaignType` (String) - "standard", "recurring", etc.
- `isRecurring` (Boolean)
- `frequencyPeriod` (Frequencies)
- `nextRun` (ISO8601DateTime)
- `lastRunDate` (ISO8601DateTime)
- `phishingCampaignRunCount` (Int)
- `allUsers` (Boolean)
- `hideFromReports` (Boolean)
- `createdAt` (ISO8601DateTime)

**Relations:**
- `emailTemplate` → PhishingTemplate
- `landingPage` → LandingPage
- `groups` → GroupsCursor
- `firstRun` → PhishingCampaignRun
- `lastRun` → PhishingCampaignRun

**Common Mistakes:**
- ❌ `status` → ✅ `active` (Boolean)
- ❌ `startDate` → ✅ `nextRun` or `lastRunDate`
- ❌ `duration` → Not available on Campaign (available on CampaignRun)

---

### PhishingCampaignRun
**Description:** A single execution of a phishing campaign

**Key Fields:**
- `id` (Int!)
- `createdAt` (ISO8601DateTime!)
- `completedAt` (ISO8601DateTime)
- `recipientCount` (Int)
- `phishPronePercentage` (Float)
- `duration` (Int)
- `output` (String)
- `groupNames` (String)

**Relations:**
- `campaign` → PhishingCampaign
- `phishingTemplate` → PhishingTemplate
- `landingPage` → LandingPage
- `campaignRecipients` → PhishingCampaignRecipientsCursor

**Common Fields:**
- ❌ `status` → Use `completedAt` to check if finished
- ❌ `name` → Get from `campaign.name`

---

### PhishingCampaignRecipient
**Description:** A recipient of a phishing campaign run

**Key Fields:**
- `id` (Int!)
- `delivered` (Boolean)
- `opened` (Boolean)
- `clicked` (Boolean)
- `clickedCount` (Int)
- `dataEntered` (Boolean)
- `reported` (Boolean)
- `reportedAt` (ISO8601DateTime)
- `bounced` (Boolean)
- `bounceReason` (String)
- `attachmentOpen` (Boolean)
- `called` (Boolean) - for callback phishing
- `callbackDataEntered` (Boolean)
- `securityCoachClicked` (Boolean)
- `browser` (String)
- `browserVersion` (String)

**Relations:**
- `user` → User
- `campaignRun` → PhishingCampaignRun

---

### TrainingCampaign
**Description:** A training campaign

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `active` (Boolean!)
- `status` (TrainingCampaignStatus)
- `startsAt` (ISO8601DateTime)
- `endsAt` (ISO8601DateTime)
- `totalUsers` (Int)
- `percentComplete` (Float)
- `enrollmentDuration` (Int)
- `enrollmentDurationType` (TrainingCampaignDurations)
- `allowPastDueCompletions` (Boolean)
- `allowSurveys` (Boolean)
- `autoEnroll` (Boolean)
- `createdAt` (ISO8601DateTime)

**Relations:**
- `groups` → GroupsCursor
- `assets` → StorePurchasesCursor

**Common Mistakes:**
- ❌ `completionRate` → ✅ `percentComplete`
- ❌ `endDate` → ✅ `endsAt`

---

### Enrollment
**Description:** A user's enrollment in training content

**Key Fields:**
- `id` (Int!)
- `status` (EnrollmentStatus)
- `completionStatus` (EnrollmentCompletionStatuses)
- `completed` (Boolean)
- `completedAt` (ISO8601DateTime)
- `createdAt` (ISO8601DateTime)
- `expiresAt` (ISO8601DateTime)
- `pastDue` (Boolean)
- `score` (Float)
- `scoreRaw` (Int)
- `active` (Boolean)
- `certifiable` (Boolean)
- `certificateUrl` (String)
- `lastStartedAt` (ISO8601DateTime)

**Relations:**
- `user` → User
- `trainingCampaign` → TrainingCampaign
- `enrollmentItem` → EnrollmentItem

---

### Group
**Description:** A group of users

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `displayName` (String)
- `memberCount` (Int)
- `groupType` (GroupTypes)
- `status` (GroupStatuses)
- `currentRiskScore` (Float) - Note: `riskScore` also exists
- `phishPronePercentage` (Float)
- `createdAt` (ISO8601DateTime)
- `ldapObjectGuid` (String)

**Relations:**
- `securityRoles` → SecurityRolesCursor

**Common Mistakes:**
- ❌ `userCount` → ✅ `memberCount`
- Use `currentRiskScore` for latest score

---

### PhishingTemplate
**Description:** An email template for phishing simulations

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `subject` (String)
- `from` (String)
- `fromDisplayName` (String)
- `replyTo` (String)
- `contentHtml` (String)
- `languageCode` (String)
- `difficulty` (Int)
- `rating` (Int)
- `archived` (Boolean)
- `hidden` (Boolean)
- `isAida` (Boolean)
- `attachmentFilename` (String)
- `attachmentType` (String)

**Relations:**
- `category` → PhishingTemplateCategory
- `landingPage` → LandingPage

---

### LandingPage
**Description:** A landing page for phishing simulations

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `language` (String)
- `active` (Boolean)
- `trackDataCapture` (Boolean)
- `archived` (Boolean)

---

### NotificationTemplate
**Description:** Email notification templates

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `type` (String)
- `subject` (String)
- `from` (String)
- `fromDisplayName` (String)
- `replyTo` (String)
- `contentHtml` (String)
- `languageCode` (String)
- `archived` (Boolean)

**Relations:**
- `category` → NotificationTemplateCategory

---

### Policy
**Description:** A policy document

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `language` (String)
- `active` (Boolean)
- `requireAcknowledgement` (Boolean)
- `publishedAt` (ISO8601DateTime)

---

### AuditLog
**Description:** System audit log entry

**Key Fields:**
- `id` (Int!)
- `activity` (String)
- `objectType` (String)
- `objectName` (String)
- `createdAt` (ISO8601DateTime)

**Relations:**
- `user` → User

---

### SecurityRole
**Description:** A security/permission role

**Key Fields:**
- `id` (Int!)
- `name` (String!)
- `description` (String)
- `builtIn` (Boolean)
- `permissionsJson` (String)

---

## Query Root Fields

Use `list_available_queries()` or `list_available_queries(category="phishing")` to discover all 94 available query fields.

**Most Common Root Fields:**
- `account` - Your account info
- `users(status, per, sortBy, sortDirection, search)` - List users
- `user(id)` - Get single user
- `userByEmail(email)` - Find user by email
- `groups(per)` - List groups
- `group(id)` - Get single group
- `phishingCampaigns(per)` - List phishing campaigns
- `phishingCampaign(id)` - Get single campaign
- `phishingCampaignRuns(per)` - List campaign runs
- `phishingCampaignRun(id)` - Get single run
- `phishingCampaignRecipients(campaignRunId, clicked, reported)` - Get recipients
- `trainingCampaigns(filter, per)` - List training campaigns
- `trainingCampaign(id)` - Get single training campaign
- `enrollments(userId, trainingCampaignId, status, per)` - List enrollments
- `enrollment(id)` - Get single enrollment
- `auditLogs(first, timeframe, objectType, userId)` - List audit logs
- `phishingTemplates(per, difficulty)` - List phishing templates
- `landingPages(per)` - List landing pages
- `notificationTemplates(per)` - List notification templates
- `policies(per)` - List policies
- `securityRoles()` - List security roles

## Field Types Reference

**Common Scalar Types:**
- `Int!` - Required integer
- `String!` - Required string
- `String` - Optional string
- `Boolean!` - Required boolean
- `Float` - Optional float
- `ISO8601DateTime` - Date/time string (e.g., "2025-10-13T17:30:00Z")
- `ISO8601Date` - Date string (e.g., "2025-10-13")

**Common Enum Types:**
- `UserStatus` - ACTIVE, ARCHIVED, INACTIVE
- `GroupStatuses` - ACTIVE, ARCHIVED
- `EnrollmentStatus` - INCOMPLETE, COMPLETE, EXPIRED
- `TrainingCampaignStatus` - ACTIVE, COMPLETED, SCHEDULED

**Cursor Types (Paginated Lists):**
- All list queries return cursor types with:
  - `nodes` - Array of items
  - `totalCount` - Total number of items
  - `pageInfo` - Pagination information

**Example:**
```graphql
users(per: 10) {
  nodes {     # Array of User objects
    id
    firstName
  }
  totalCount  # Total users available
}
```

## Tips for Writing Queries

1. **Always use `nodes` for lists:**
   ```graphql
   users {
     nodes {  # ← Required!
       id
       name
     }
   }
   ```

2. **Check if field requires arguments:**
   - Use `get_schema_type_info("User")` to see field details
   - Or use `list_available_queries()` to see root field arguments

3. **Pagination:**
   - Most list queries accept `per` parameter (default varies, max usually 100)
   - Use `page` for subsequent pages

4. **Filtering:**
   - Many queries have specific filters (status, search, etc.)
   - Check `list_available_queries()` for available arguments

5. **Sorting:**
   - Some queries support `sortBy` and `sortDirection`
   - Example: `users(sortBy: CURRENT_RISK_SCORE, sortDirection: DESC)`

## Common Query Patterns

**Get users with risk scores:**
```graphql
users(per: 50, sortBy: CURRENT_RISK_SCORE, sortDirection: DESC) {
  nodes {
    id
    firstName
    lastName
    currentRiskScore
    phishPronePercentage
  }
}
```

**Get campaign with runs:**
```graphql
phishingCampaign(id: 123) {
  id
  name
  lastRun {
    id
    recipientCount
    phishPronePercentage
  }
}
```

**Get recipients who clicked:**
```graphql
phishingCampaignRecipients(campaignRunId: 456, clicked: true) {
  nodes {
    user {
      firstName
      lastName
    }
    clickedCount
    dataEntered
  }
}
```

## See Also

- Use `get_schema_type_info(type_name)` for any type's complete field list
- Use `list_available_queries(category)` to browse all query fields
- Use `list_quick_queries()` to see all 92+ pre-optimized queries
- Check [QUERY_LIBRARY_USAGE.md](QUERY_LIBRARY_USAGE.md) for query examples
