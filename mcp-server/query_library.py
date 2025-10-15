"""Query Library for KnowBe4 GraphQL MCP Server.

Pre-optimized queries for fast user experience.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
from extended_queries import ExtendedQueries
from advanced_queries import AdvancedQueries
from comprehensive_queries import ComprehensiveQueries


class QueryLibrary:
    """Library of optimized GraphQL queries for KnowBe4.

    Organized by category for quick access.
    """

    # Account & Tenant queries
    TENANT_INFO = """
query GetTenantInfo {
  account {
    id
    displayName
    companyName
    timeZone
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
"""

    SECURITY_SETTINGS = """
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
  }
}
"""

    # User Management queries
    ACTIVE_USER_COUNT = """
query GetActiveUserCount {
  account {
    allUserCount
    standardUserCount
    numberOfStandardSeats
  }
}
"""

    ALL_ACTIVE_USERS = """
query GetAllActiveUsers {
  users(status: ACTIVE, per: 100) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      jobTitle
      department
      status
      currentRiskScore
    }
  }
}
"""

    HIGH_RISK_USERS = """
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
"""

    # Phishing Campaign queries
    ACTIVE_PHISHING_CAMPAIGNS = """
query GetActivePhishingCampaigns {
  phishingCampaigns {
    nodes {
      id
      name
      active
      campaignType
      nextRun
      lastRunDate
      phishingCampaignRunCount
    }
  }
}
"""

    # Training Campaign queries
    ACTIVE_TRAINING_CAMPAIGNS = """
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
    }
  }
}
"""

    LOW_COMPLETION_TRAINING = """
query GetLowCompletionTraining {
  trainingCampaigns(filter: ACTIVE) {
    nodes {
      id
      name
      status
      totalUsers
      percentComplete
      startsAt
      endsAt
    }
  }
}
"""

    # Groups queries
    ALL_GROUPS = """
query GetAllGroups {
  groups(per: 100) {
    nodes {
      id
      name
      status
      memberCount
      groupType
    }
  }
}
"""

    GROUPS_WITH_RISK_SCORES = """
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
"""

    # Risk Scores queries
    ORGANIZATION_RISK_SCORE = """
query GetOrganizationRiskScore {
  account {
    latestRiskScore
    phishPronePercentage
    percentageUsersPhished
    percentageUsersTrained
  }
}
"""

    INDUSTRY_BENCHMARKS = """
query GetIndustryBenchmarks {
  industryBenchmarks(per: 50) {
    nodes {
      industryName
      riskScore
      phishPronePercentage
    }
  }
  account {
    latestRiskScore
    phishPronePercentage
    industry {
      name
    }
  }
}
"""

    # Audit Logs queries
    RECENT_AUDIT_LOGS = """
query GetRecentAuditLogs {
  auditLogs(first: 50, timeframe: LAST_7_DAYS) {
    nodes {
      id
      activity
      objectType
      objectName
      createdAt
      user {
        id
        firstName
        lastName
      }
    }
  }
}
"""

    # Parameterized query templates
    FIND_USER_TEMPLATE = """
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
"""

    USER_DETAILS_TEMPLATE = """
query GetUserDetails($userId: ID!) {
  user(id: $userId) {
    id
    firstName
    lastName
    employeeNumber
    jobTitle
    department
    location
    currentRiskScore
    phishPronePercentage
    status
  }
}
"""

    INCOMPLETE_ENROLLMENTS_TEMPLATE = """
query GetIncompleteEnrollments($campaignId: Int!) {
  enrollments(
    trainingCampaignId: $campaignId
    status: INCOMPLETE
    per: 100
  ) {
    nodes {
      id
      status
      createdAt
      expiresAt
      pastDue
      user {
        id
        firstName
        lastName
        employeeNumber
        department
      }
    }
  }
}
"""

    USER_ENROLLMENTS_TEMPLATE = """
query GetUserEnrollments($userId: Int!) {
  enrollments(userId: $userId, per: 100) {
    nodes {
      id
      status
      createdAt
      completedAt
      expiresAt
      pastDue
      score
      trainingCampaign {
        id
        name
      }
    }
  }
}
"""

    @classmethod
    def get_query(cls, query_name: str) -> Optional[str]:
        """Get a query by name.

        Args:
            query_name: Name of the query (e.g., 'TENANT_INFO').

        Returns:
            Query string or None if not found.
        """
        # Check base library first
        query = getattr(cls, query_name, None)
        if query:
            return query

        # Check extended library
        query = ExtendedQueries.get_query(query_name)
        if query:
            return query

        # Check advanced library
        query = AdvancedQueries.get_query(query_name)
        if query:
            return query

        # Check comprehensive library
        return ComprehensiveQueries.get_query(query_name)

    @classmethod
    def list_queries(cls) -> Dict[str, List[str]]:
        """List all available queries organized by category.

        Returns:
            Dictionary of categories with query names.
        """
        return {
            "Account & Tenant": [
                "TENANT_INFO",
                "SECURITY_SETTINGS",
                "ACCOUNT_RISK_HISTORY"
            ],
            "User Management": [
                "ACTIVE_USER_COUNT",
                "ALL_ACTIVE_USERS",
                "HIGH_RISK_USERS",
                "FIND_USER_TEMPLATE",
                "USER_DETAILS_TEMPLATE",
                "USERS_WITH_CUSTOM_FIELDS",
                "ADMIN_USERS",
                "ARCHIVED_USERS"
            ],
            "Phishing Campaigns": [
                "ACTIVE_PHISHING_CAMPAIGNS",
                "CAMPAIGN_PERFORMANCE_COMPARISON"
            ],
            "Phishing Runs": [
                "RECENT_PHISHING_RUNS",
                "PHISHING_RUN_DETAILS_TEMPLATE"
            ],
            "Training Campaigns": [
                "ACTIVE_TRAINING_CAMPAIGNS",
                "LOW_COMPLETION_TRAINING",
                "TRAINING_COMPLETION_STATUS"
            ],
            "Enrollments": [
                "INCOMPLETE_ENROLLMENTS_TEMPLATE",
                "USER_ENROLLMENTS_TEMPLATE",
                "TRAINING_ENROLLMENTS_BY_STATUS_TEMPLATE"
            ],
            "Groups": [
                "ALL_GROUPS",
                "GROUPS_WITH_RISK_SCORES",
                "GROUPS_WITH_MEMBERS_TEMPLATE",
                "EMPTY_GROUPS"
            ],
            "Risk Scores & History": [
                "ORGANIZATION_RISK_SCORE",
                "INDUSTRY_BENCHMARKS",
                "RISK_SCORE_HISTORY_TEMPLATE",
                "GROUP_RISK_HISTORY_TEMPLATE"
            ],
            "Templates & Content": [
                "PHISHING_TEMPLATES",
                "ALL_LANDING_PAGES",
                "LANDING_PAGE_CATEGORIES"
            ],
            "Domains & Configuration": [
                "ALLOWED_DOMAINS",
                "PHISH_DOMAINS",
                "LANDING_DOMAINS",
                "ALL_IP_RANGES"
            ],
            "Policies & Compliance": [
                "ALL_POLICIES",
                "ALL_SECURITY_ROLES"
            ],
            "Physical Security": [
                "USB_CAMPAIGNS",
                "PHYSICAL_QR_CAMPAIGNS"
            ],
            "Second Chance (PAB)": [
                "SECOND_CHANCE_OVERVIEW",
                "SECOND_CHANCE_SETTINGS"
            ],
            "Audit & Reporting": [
                "RECENT_AUDIT_LOGS",
                "AUDIT_LOGS_BY_TYPE_TEMPLATE",
                "RECENT_USER_ACTIVITY_TEMPLATE"
            ],
            "Integration & Sync": [
                "LDAP_SYNC_REPORTS",
                "ASSESSMENT_INDUSTRY_BENCHMARKS"
            ],
            "Store & Licensing": [
                "STORE_PURCHASES",
                "ALL_API_TOKENS"
            ],
            "Notification Templates": [
                "ALL_NOTIFICATION_TEMPLATES",
                "NOTIFICATION_TEMPLATE_CATEGORIES",
                "NOTIFICATION_TEMPLATE_DETAILS_TEMPLATE"
            ],
            "Callback Phishing (Vishing)": [
                "ALL_CALLBACK_PHISHING_TEMPLATES",
                "CALLBACK_PHISHING_GREETING_TEMPLATES",
                "CALLBACK_PHISHING_RESPONSE_TEMPLATES"
            ],
            "Campaign Recipients & Results": [
                "PHISHING_CAMPAIGN_RECIPIENTS_TEMPLATE",
                "HIGH_RISK_RECIPIENTS_TEMPLATE",
                "USERS_WHO_REPORTED_TEMPLATE"
            ],
            "Template Management": [
                "PHISHING_TEMPLATE_CATEGORIES",
                "TEMPLATE_LANGUAGES",
                "TEMPLATE_TOPICS",
                "PHISHING_TEMPLATES_BY_DIFFICULTY_TEMPLATE",
                "PHISHING_TEMPLATES_DETAILED",
                "PHYSICAL_QR_TEMPLATES"
            ],
            "Assessment & Testing": [
                "ASSESSMENT_DOMAINS",
                "ASSESSMENT_RESULTS_TEMPLATE"
            ],
            "Second Chance Detailed": [
                "SECOND_CHANCE_DEVICES",
                "SECOND_CHANCE_USERS",
                "SECOND_CHANCE_URLS",
                "SECOND_CHANCE_DOMAINS",
                "SECOND_CHANCE_POST_ACTIONS"
            ],
            "Reporting & Analytics": [
                "REPORT_CATEGORIES",
                "REPORT_PERMISSION_GROUPS_TEMPLATE"
            ],
            "LDAP Sync Detailed": [
                "LDAP_SYNC_REPORT_DETAILS_TEMPLATE",
                "LDAP_SYNC_REPORT_ITEMS_TEMPLATE"
            ],
            "Email Configuration": [
                "DKIM_CONFIGS",
                "DMI_CONFIGS"
            ],
            "User Activity & Timeline": [
                "USER_TIMELINE_TEMPLATE",
                "USER_BY_EMAIL_TEMPLATE"
            ],
            "Physical QR Detailed": [
                "PHYSICAL_QR_CAMPAIGN_RESULTS_TEMPLATE"
            ],
            "Advanced Risk Analysis": [
                "USERS_BY_RISK_RANGE_TEMPLATE",
                "GROUPS_BY_RISK_RANGE"
            ],
            "Environment & Settings": [
                "ENVIRONMENT_QUESTIONNAIRE",
                "ENVIRONMENT_SURVEY_QUESTIONNAIRE",
                "CUSTOM_EVENT_TYPES",
                "ASAP_PROGRAM"
            ],
            "Industries & Configuration": [
                "ALL_INDUSTRIES",
                "DKIM_CONFIG_TEMPLATE",
                "AIDA_USAGE_DISCLAIMERS"
            ],
            "Advanced Audit Logging": [
                "AUDIT_LOG_EXTENDED_TEMPLATE",
                "AUDIT_LOG_OBJECT_SEARCH",
                "AUDIT_LOGS_LAST_30_DAYS",
                "AUDIT_LOGS_BY_USER_TEMPLATE",
                "AUDIT_LOGS_BY_ACTIVITY_TEMPLATE"
            ],
            "Advanced User Filtering": [
                "USERS_BY_DEPARTMENT_TEMPLATE",
                "USERS_BY_STATUS_TEMPLATE",
                "USERS_BY_GROUP_TEMPLATE",
                "USERS_SORTED_BY_RISK"
            ],
            "Advanced Group Filtering": [
                "GROUPS_BY_TYPE_TEMPLATE",
                "GROUPS_BY_STATUS_TEMPLATE",
                "GROUPS_WITH_HIGH_RISK"
            ],
            "Advanced Campaign Filtering": [
                "PHISHING_CAMPAIGNS_BY_TYPE_TEMPLATE",
                "PHISHING_CAMPAIGNS_WITH_SEARCH_TEMPLATE",
                "PHISHING_RUNS_BY_CAMPAIGN_TEMPLATE",
                "TRAINING_CAMPAIGNS_BY_STATUS_TEMPLATE",
                "TRAINING_CAMPAIGNS_WITH_SEARCH_TEMPLATE"
            ],
            "Advanced Template Filtering": [
                "PHISHING_TEMPLATES_BY_CATEGORY_TEMPLATE",
                "PHISHING_TEMPLATES_BY_TOPIC_TEMPLATE",
                "PHISHING_TEMPLATES_BY_LANGUAGE_TEMPLATE",
                "NOTIFICATION_TEMPLATES_BY_CATEGORY_TEMPLATE",
                "NOTIFICATION_TEMPLATES_BY_TYPE_TEMPLATE",
                "CALLBACK_PHISHING_BY_DIFFICULTY_TEMPLATE",
                "CALLBACK_PHISHING_BY_TOPIC_TEMPLATE"
            ],
            "Advanced Enrollment & Training": [
                "ENROLLMENTS_BY_CAMPAIGN_TEMPLATE",
                "ENROLLMENTS_PAST_DUE"
            ],
            "Advanced Landing Pages & Policies": [
                "LANDING_PAGES_BY_CATEGORY_TEMPLATE",
                "LANDING_PAGES_BY_TYPE_TEMPLATE",
                "POLICIES_WITH_SEARCH_TEMPLATE",
                "ACTIVE_POLICIES"
            ],
            "Advanced Physical Security": [
                "PHYSICAL_QR_CAMPAIGN_LOCATION_TEMPLATE"
            ],
            "Advanced Store & Roles": [
                "STORE_PURCHASES_BY_TYPE_TEMPLATE",
                "ACTIVE_STORE_PURCHASES",
                "SECURITY_ROLES_WITH_SEARCH_TEMPLATE"
            ]
        }

    @classmethod
    def get_query_description(cls, query_name: str) -> str:
        """Get human-readable description of a query.

        Args:
            query_name: Name of the query.

        Returns:
            Description string.
        """
        descriptions = {
            # Base queries
            "TENANT_INFO": "Get comprehensive tenant/account information",
            "SECURITY_SETTINGS": "Get account security settings",
            "ACTIVE_USER_COUNT": "Get count of active users",
            "ALL_ACTIVE_USERS": "List all active users (up to 100)",
            "HIGH_RISK_USERS": "List users with highest risk scores",
            "FIND_USER_TEMPLATE": "Find users by search term (requires $searchTerm variable)",
            "USER_DETAILS_TEMPLATE": "Get detailed user information (requires $userId variable)",
            "ACTIVE_PHISHING_CAMPAIGNS": "List all active phishing campaigns",
            "ACTIVE_TRAINING_CAMPAIGNS": "List all active training campaigns",
            "LOW_COMPLETION_TRAINING": "List active training campaigns with completion stats",
            "INCOMPLETE_ENROLLMENTS_TEMPLATE": "Get incomplete enrollments for campaign (requires $campaignId variable)",
            "USER_ENROLLMENTS_TEMPLATE": "Get all enrollments for a user (requires $userId variable)",
            "ALL_GROUPS": "List all groups",
            "GROUPS_WITH_RISK_SCORES": "List groups with risk score data",
            "ORGANIZATION_RISK_SCORE": "Get organization-wide risk metrics",
            "INDUSTRY_BENCHMARKS": "Compare risk scores to industry benchmarks",
            "RECENT_AUDIT_LOGS": "Get recent audit log entries (last 7 days)",
            # Extended queries
            "ACCOUNT_RISK_HISTORY": "Get account risk score history over time",
            "USERS_WITH_CUSTOM_FIELDS": "List all users including custom field data",
            "ADMIN_USERS": "List all administrative users and their roles",
            "ARCHIVED_USERS": "List all archived users with archive dates",
            "CAMPAIGN_PERFORMANCE_COMPARISON": "Compare performance metrics across phishing campaigns",
            "RECENT_PHISHING_RUNS": "List recent phishing campaign runs with metrics",
            "PHISHING_RUN_DETAILS_TEMPLATE": "Get detailed information for a specific phishing run (requires $runId variable)",
            "TRAINING_COMPLETION_STATUS": "List training campaigns with detailed completion status",
            "TRAINING_ENROLLMENTS_BY_STATUS_TEMPLATE": "Get enrollments filtered by status (requires $status variable)",
            "GROUPS_WITH_MEMBERS_TEMPLATE": "Get group details and members (requires $groupId variable)",
            "EMPTY_GROUPS": "List all groups with their member counts",
            "RISK_SCORE_HISTORY_TEMPLATE": "Get risk score history for a user (requires $userId variable)",
            "GROUP_RISK_HISTORY_TEMPLATE": "Get risk score history for a group (requires $groupId variable)",
            "PHISHING_TEMPLATES": "List all phishing email templates",
            "ALL_LANDING_PAGES": "List all landing pages",
            "LANDING_PAGE_CATEGORIES": "List all landing page categories",
            "ALLOWED_DOMAINS": "List all allowed email domains and their verification status",
            "PHISH_DOMAINS": "List all phishing simulation domains",
            "LANDING_DOMAINS": "List all landing page domains",
            "ALL_IP_RANGES": "List all configured IP ranges",
            "ALL_POLICIES": "List all policies with acknowledgement requirements",
            "ALL_SECURITY_ROLES": "List all security roles and permissions",
            "USB_CAMPAIGNS": "List all USB drive test campaigns",
            "PHYSICAL_QR_CAMPAIGNS": "List all physical QR code campaigns",
            "SECOND_CHANCE_OVERVIEW": "Get Second Chance/Phish Alert Button overview and statistics",
            "SECOND_CHANCE_SETTINGS": "Get Second Chance/Phish Alert Button configuration",
            "AUDIT_LOGS_BY_TYPE_TEMPLATE": "Get audit logs filtered by object type (requires $objectType variable)",
            "RECENT_USER_ACTIVITY_TEMPLATE": "Get recent activity for a specific user (requires $userId variable)",
            "LDAP_SYNC_REPORTS": "List all LDAP synchronization reports",
            "ASSESSMENT_INDUSTRY_BENCHMARKS": "Get assessment benchmarking data by industry",
            "STORE_PURCHASES": "List all store purchases and licenses",
            # Advanced queries
            "ALL_NOTIFICATION_TEMPLATES": "List all notification email templates",
            "NOTIFICATION_TEMPLATE_CATEGORIES": "List notification template categories",
            "NOTIFICATION_TEMPLATE_DETAILS_TEMPLATE": "Get detailed notification template (requires $templateId variable)",
            "ALL_CALLBACK_PHISHING_TEMPLATES": "List all callback/vishing phishing templates",
            "CALLBACK_PHISHING_GREETING_TEMPLATES": "List callback phishing greeting audio templates",
            "CALLBACK_PHISHING_RESPONSE_TEMPLATES": "List callback phishing response audio templates",
            "PHISHING_CAMPAIGN_RECIPIENTS_TEMPLATE": "Get all recipients for a campaign run (requires $campaignRunId variable)",
            "HIGH_RISK_RECIPIENTS_TEMPLATE": "Get recipients who clicked in a campaign (requires $campaignRunId variable)",
            "USERS_WHO_REPORTED_TEMPLATE": "Get recipients who reported phishing (requires $campaignRunId variable)",
            "PHISHING_TEMPLATE_CATEGORIES": "List all phishing template categories",
            "TEMPLATE_LANGUAGES": "List all available template languages",
            "TEMPLATE_TOPICS": "List all template topics/themes",
            "PHISHING_TEMPLATES_BY_DIFFICULTY_TEMPLATE": "Get templates by difficulty level (requires $difficulty variable)",
            "PHISHING_TEMPLATES_DETAILED": "List phishing templates with detailed information",
            "PHYSICAL_QR_TEMPLATES": "List physical QR code templates",
            "ASSESSMENT_DOMAINS": "List assessment domains",
            "ASSESSMENT_RESULTS_TEMPLATE": "Get assessment results (requires $assessmentId variable)",
            "SECOND_CHANCE_DEVICES": "List all Second Chance/PAB enrolled devices",
            "SECOND_CHANCE_USERS": "List all users enrolled in Second Chance/PAB",
            "SECOND_CHANCE_URLS": "List Second Chance URL policies",
            "SECOND_CHANCE_DOMAINS": "List Second Chance domain exclusions",
            "SECOND_CHANCE_POST_ACTIONS": "List Second Chance post-report actions",
            "REPORT_CATEGORIES": "List all report categories",
            "REPORT_PERMISSION_GROUPS_TEMPLATE": "Get groups with report access (requires $reportId variable)",
            "LDAP_SYNC_REPORT_DETAILS_TEMPLATE": "Get LDAP sync report details (requires $reportId variable)",
            "LDAP_SYNC_REPORT_ITEMS_TEMPLATE": "Get LDAP sync report items (requires $reportId variable)",
            "DKIM_CONFIGS": "Get DKIM email authentication configurations",
            "DMI_CONFIGS": "Get DMI (Domain Message Interface) configurations",
            "USER_TIMELINE_TEMPLATE": "Get user's complete activity timeline (requires $userId variable)",
            "USER_BY_EMAIL_TEMPLATE": "Find user by email address (requires $email variable)",
            "PHYSICAL_QR_CAMPAIGN_RESULTS_TEMPLATE": "Get physical QR campaign results (requires $campaignId variable)",
            "USERS_BY_RISK_RANGE_TEMPLATE": "Get users within risk score range (requires $minRisk, $maxRisk variables)",
            "GROUPS_BY_RISK_RANGE": "List all groups with risk score data",
            "ENVIRONMENT_QUESTIONNAIRE": "Get environment questionnaire responses",
            "ENVIRONMENT_SURVEY_QUESTIONNAIRE": "Get environment survey questionnaire responses",
            "CUSTOM_EVENT_TYPES": "List custom event types and sources",
            "ASAP_PROGRAM": "Get ASAP (Automated Security Awareness Program) details",
            "ALL_API_TOKENS": "List all API tokens and their access scopes",
            # Comprehensive queries
            "ALL_INDUSTRIES": "List all available industries",
            "DKIM_CONFIG_TEMPLATE": "Get DKIM configuration for a specific domain (requires $domainId variable)",
            "AUDIT_LOG_EXTENDED_TEMPLATE": "Get extended audit log details (requires $logId variable)",
            "AUDIT_LOG_OBJECT_SEARCH": "Search audit logs by object type and text (requires $objectType variable)",
            "PHYSICAL_QR_CAMPAIGN_LOCATION_TEMPLATE": "Get physical QR campaign location details (requires $locationId variable)",
            "AIDA_USAGE_DISCLAIMERS": "List AIDA usage disclaimer acknowledgements",
            "USERS_BY_DEPARTMENT_TEMPLATE": "Find users by department (requires $department variable)",
            "USERS_BY_STATUS_TEMPLATE": "Get users filtered by status (requires $status variable)",
            "USERS_BY_GROUP_TEMPLATE": "Get users in a specific group (requires $groupId variable)",
            "USERS_SORTED_BY_RISK": "Get users sorted by risk score",
            "GROUPS_BY_TYPE_TEMPLATE": "Get groups filtered by type (requires $type variable)",
            "GROUPS_BY_STATUS_TEMPLATE": "Get groups filtered by status (requires $status variable)",
            "GROUPS_WITH_HIGH_RISK": "Get groups sorted by highest risk scores",
            "PHISHING_CAMPAIGNS_BY_TYPE_TEMPLATE": "Get phishing campaigns by type (requires $type variable)",
            "PHISHING_CAMPAIGNS_WITH_SEARCH_TEMPLATE": "Search phishing campaigns (requires $search variable)",
            "PHISHING_RUNS_BY_CAMPAIGN_TEMPLATE": "Get all runs for a specific campaign (requires $campaignId variable)",
            "PHISHING_TEMPLATES_BY_CATEGORY_TEMPLATE": "Get phishing templates by category (requires $categoryId variable)",
            "PHISHING_TEMPLATES_BY_TOPIC_TEMPLATE": "Get phishing templates by topic (requires $topicId variable)",
            "PHISHING_TEMPLATES_BY_LANGUAGE_TEMPLATE": "Get phishing templates by language (requires $languageCode variable)",
            "TRAINING_CAMPAIGNS_BY_STATUS_TEMPLATE": "Get training campaigns by status (requires $statuses variable)",
            "TRAINING_CAMPAIGNS_WITH_SEARCH_TEMPLATE": "Search training campaigns (requires $search variable)",
            "ENROLLMENTS_BY_CAMPAIGN_TEMPLATE": "Get enrollments for a specific campaign (requires $trainingCampaignId variable)",
            "ENROLLMENTS_PAST_DUE": "Get all past due enrollments",
            "LANDING_PAGES_BY_CATEGORY_TEMPLATE": "Get landing pages by category (requires $categoryId variable)",
            "LANDING_PAGES_BY_TYPE_TEMPLATE": "Get landing pages by type (requires $type variable)",
            "POLICIES_WITH_SEARCH_TEMPLATE": "Search policies (requires $search variable)",
            "ACTIVE_POLICIES": "Get all active policies",
            "SECURITY_ROLES_WITH_SEARCH_TEMPLATE": "Search security roles (requires $search variable)",
            "STORE_PURCHASES_BY_TYPE_TEMPLATE": "Get store purchases by type (requires $purchaseType variable)",
            "ACTIVE_STORE_PURCHASES": "Get all active store purchases",
            "NOTIFICATION_TEMPLATES_BY_CATEGORY_TEMPLATE": "Get notification templates by category (requires $categoryIds variable)",
            "NOTIFICATION_TEMPLATES_BY_TYPE_TEMPLATE": "Get notification templates by type (requires $type variable)",
            "CALLBACK_PHISHING_BY_DIFFICULTY_TEMPLATE": "Get callback phishing templates by difficulty (requires $difficulty variable)",
            "CALLBACK_PHISHING_BY_TOPIC_TEMPLATE": "Get callback phishing templates by topic (requires $topicId variable)",
            "AUDIT_LOGS_LAST_30_DAYS": "Get audit logs from the last 30 days",
            "AUDIT_LOGS_BY_USER_TEMPLATE": "Get audit logs for a specific user (requires $userId variable)",
            "AUDIT_LOGS_BY_ACTIVITY_TEMPLATE": "Get audit logs by activity type (requires $activity variable)"
        }
        return descriptions.get(query_name, "No description available")


class QueryCache:
    """Simple in-memory cache for query results.

    Improves response time for frequently accessed data.
    """

    def __init__(self, default_ttl: int = 300):
        """Initialize cache.

        Args:
            default_ttl: Default time-to-live in seconds (default: 5 minutes).
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl

    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired.

        Args:
            key: Cache key.

        Returns:
            Cached value or None if expired/not found.
        """
        if key not in self.cache:
            return None

        entry = self.cache[key]
        now = datetime.now()

        # Double-check TTL verification (SECURITY FIX: L4)
        # Check both expires_at and created_at + default_ttl to catch:
        # - Clock skew
        # - TTL changes after cache creation
        # - Memory corruption
        if now > entry["expires_at"]:
            del self.cache[key]
            return None

        # Additional verification: check if entry has exceeded default TTL
        # This catches cases where expires_at might be tampered with
        time_since_creation = (now - entry["created_at"]).total_seconds()
        if time_since_creation > self.default_ttl:
            del self.cache[key]
            return None

        return entry["value"]

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set cache value with TTL.

        Args:
            key: Cache key.
            value: Value to cache.
            ttl: Time-to-live in seconds (uses default if not specified).
        """
        ttl = ttl or self.default_ttl
        self.cache[key] = {
            "value": value,
            "expires_at": datetime.now() + timedelta(seconds=ttl),
            "created_at": datetime.now()
        }

    def clear(self) -> None:
        """Clear all cached entries."""
        self.cache.clear()

    def remove(self, key: str) -> bool:
        """Remove specific cache entry.

        Args:
            key: Cache key.

        Returns:
            True if removed, False if not found.
        """
        if key in self.cache:
            del self.cache[key]
            return True
        return False

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.

        Returns:
            Dictionary with cache stats.
        """
        now = datetime.now()
        active_entries = sum(1 for entry in self.cache.values() if now <= entry["expires_at"])

        return {
            "total_entries": len(self.cache),
            "active_entries": active_entries,
            "expired_entries": len(self.cache) - active_entries
        }
