"""Comprehensive Query Library for KnowBe4 GraphQL MCP Server.

Covers remaining uncovered query fields and advanced use cases.
"""

from typing import List, Optional

class ComprehensiveQueries:
    """Comprehensive queries covering all remaining schema query fields and advanced filtering scenarios.

    Provides complete coverage of the KnowBe4 GraphQL API.
    """

    # ====================
    # Missing Query Fields (6 uncovered)
    # ====================

    ALL_INDUSTRIES = """
query GetAllIndustries {
  industries {
    nodes {
      id
      name
      description
    }
  }
}
"""

    DKIM_CONFIG_TEMPLATE = """
query GetDKIMConfig($domainId: Int!) {
  dkimConfig(id: $domainId) {
    id
    domain
    dkimSelector
    dkimPublicKey
    verificationStatus
    active
  }
}
"""

    AUDIT_LOG_EXTENDED_TEMPLATE = """
query GetAuditLogExtended($logId: ID!) {
  auditLogExtended(id: $logId) {
    id
    activity
    objectType
    objectId
    objectName
    objectData
    ipAddress
    userAgent
    createdAt
    user {
      id
      firstName
      lastName
      employeeNumber
    }
  }
}
"""

    AUDIT_LOG_OBJECT_SEARCH = """
query SearchAuditLogsByObject($objectType: String!, $objectSearch: String, $per: Int) {
  auditLogObjectSearch(objectType: $objectType, objectSearch: $objectSearch, per: $per) {
    nodes {
      id
      activity
      objectType
      objectId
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

    PHYSICAL_QR_CAMPAIGN_LOCATION_TEMPLATE = """
query GetPhysicalQRCampaignLocation($locationId: Int!) {
  physicalQrCampaignLocation(id: $locationId) {
    id
    name
    description
    physicalQrCampaign {
      id
      name
    }
    scannedCount
    dataEnteredCount
    reportedCount
    qrCodeUrl
  }
}
"""

    AIDA_USAGE_DISCLAIMERS = """
query GetAIDAUsageDisclaimers {
  aidaUsageDisclaimerAcknowledgements {
    nodes {
      id
      acknowledgedAt
      user {
        id
        firstName
        lastName
      }
    }
  }
}
"""

    # ====================
    # Advanced User Queries with Filters
    # ====================

    USERS_BY_DEPARTMENT_TEMPLATE = """
query GetUsersByDepartment($department: String!) {
  users(search: $department, per: 100) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      department
      jobTitle
      currentRiskScore
      status
    }
  }
}
"""

    USERS_BY_STATUS_TEMPLATE = """
query GetUsersByStatus($status: UserStatus!) {
  users(status: $status, per: 100) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      department
      status
      archived
      archivedAt
    }
  }
}
"""

    USERS_BY_GROUP_TEMPLATE = """
query GetUsersByGroup($groupId: Int!) {
  users(groupId: $groupId, per: 100) {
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

    USERS_SORTED_BY_RISK = """
query GetUsersSortedByRisk($sortDirection: SortDirection) {
  users(sortBy: CURRENT_RISK_SCORE, sortDirection: $sortDirection, per: 100) {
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

    # ====================
    # Advanced Group Queries
    # ====================

    GROUPS_BY_TYPE_TEMPLATE = """
query GetGroupsByType($type: GroupType!) {
  groups(type: $type, per: 100) {
    nodes {
      id
      name
      groupType
      memberCount
      status
      currentRiskScore
    }
  }
}
"""

    GROUPS_BY_STATUS_TEMPLATE = """
query GetGroupsByStatus($status: GroupStatus!) {
  groups(status: $status, per: 100) {
    nodes {
      id
      name
      groupType
      memberCount
      status
      currentRiskScore
    }
  }
}
"""

    GROUPS_WITH_HIGH_RISK = """
query GetGroupsWithHighRisk {
  groups(sortBy: RISK_SCORE, sortDirection: DESC, per: 50) {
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

    # ====================
    # Advanced Phishing Campaign Queries
    # ====================

    PHISHING_CAMPAIGNS_BY_TYPE_TEMPLATE = """
query GetPhishingCampaignsByType($type: CampaignType!) {
  phishingCampaigns(type: $type, per: 50) {
    nodes {
      id
      name
      campaignType
      active
      nextRun
      lastRunDate
      phishingCampaignRunCount
    }
  }
}
"""

    PHISHING_CAMPAIGNS_WITH_SEARCH_TEMPLATE = """
query SearchPhishingCampaigns($search: String!) {
  phishingCampaigns(search: $search, per: 50) {
    nodes {
      id
      name
      campaignType
      active
      nextRun
      lastRunDate
    }
  }
}
"""

    PHISHING_RUNS_BY_CAMPAIGN_TEMPLATE = """
query GetPhishingRunsByCampaign($campaignId: Int!) {
  phishingCampaignRuns(campaignId: $campaignId, per: 50) {
    nodes {
      id
      createdAt
      completedAt
      recipientCount
      phishPronePercentage
      openedCount
      clickedCount
      repliedCount
      attachmentOpenCount
      dataEnteredCount
      reportedCount
    }
  }
}
"""

    # ====================
    # Advanced Template Queries
    # ====================

    PHISHING_TEMPLATES_BY_CATEGORY_TEMPLATE = """
query GetPhishingTemplatesByCategory($categoryId: Int!) {
  phishingTemplates(categoryId: $categoryId, per: 100) {
    nodes {
      id
      name
      difficulty
      languageCode
      subject
      from
      fromDisplayName
      category {
        id
        name
      }
      rating
      archived
    }
  }
}
"""

    PHISHING_TEMPLATES_BY_TOPIC_TEMPLATE = """
query GetPhishingTemplatesByTopic($topicId: Int!) {
  phishingTemplates(topicId: $topicId, per: 100) {
    nodes {
      id
      name
      difficulty
      category {
        id
        name
      }
      languageCode
      archived
    }
  }
}
"""

    PHISHING_TEMPLATES_BY_LANGUAGE_TEMPLATE = """
query GetPhishingTemplatesByLanguage($languageCode: String!) {
  phishingTemplates(languageCode: $languageCode, per: 100) {
    nodes {
      id
      name
      difficulty
      languageCode
      category {
        id
        name
      }
      archived
    }
  }
}
"""

    # ====================
    # Advanced Training Campaign Queries
    # ====================

    TRAINING_CAMPAIGNS_BY_STATUS_TEMPLATE = """
query GetTrainingCampaignsByStatus($statuses: [TrainingCampaignStatus!]!) {
  trainingCampaigns(statuses: $statuses, per: 100) {
    nodes {
      id
      name
      status
      active
      startsAt
      endsAt
      totalUsers
      percentComplete
    }
  }
}
"""

    TRAINING_CAMPAIGNS_WITH_SEARCH_TEMPLATE = """
query SearchTrainingCampaigns($search: String!) {
  trainingCampaigns(search: $search, per: 50) {
    nodes {
      id
      name
      status
      active
      startsAt
      endsAt
      totalUsers
      percentComplete
    }
  }
}
"""

    # ====================
    # Advanced Enrollment Queries
    # ====================

    ENROLLMENTS_BY_CAMPAIGN_TEMPLATE = """
query GetEnrollmentsByCampaign($trainingCampaignId: Int!, $status: EnrollmentStatus) {
  enrollments(trainingCampaignId: $trainingCampaignId, status: $status, per: 100) {
    nodes {
      id
      status
      completionStatus
      createdAt
      completedAt
      expiresAt
      pastDue
      score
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

    ENROLLMENTS_PAST_DUE = """
query GetPastDueEnrollments {
  enrollments(pastDue: true, per: 100) {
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
      trainingCampaign {
        id
        name
      }
    }
  }
}
"""

    # ====================
    # Advanced Landing Page Queries
    # ====================

    LANDING_PAGES_BY_CATEGORY_TEMPLATE = """
query GetLandingPagesByCategory($categoryId: Int!) {
  landingPages(categoryId: $categoryId, per: 100) {
    nodes {
      id
      name
      language
      trackDataCapture
      active
      category {
        id
        name
      }
    }
  }
}
"""

    LANDING_PAGES_BY_TYPE_TEMPLATE = """
query GetLandingPagesByType($type: LandingPageType!) {
  landingPages(type: $type, per: 100) {
    nodes {
      id
      name
      language
      trackDataCapture
      active
    }
  }
}
"""

    # ====================
    # Advanced Policy Queries
    # ====================

    POLICIES_WITH_SEARCH_TEMPLATE = """
query SearchPolicies($search: String!) {
  policies(search: $search, per: 50) {
    nodes {
      id
      name
      language
      active
      requireAcknowledgement
      publishedAt
      updatedAt
    }
  }
}
"""

    ACTIVE_POLICIES = """
query GetActivePolicies {
  policies(active: true, per: 100) {
    nodes {
      id
      name
      language
      active
      requireAcknowledgement
      publishedAt
      acknowledgementCount
    }
  }
}
"""

    # ====================
    # Advanced Security Role Queries
    # ====================

    SECURITY_ROLES_WITH_SEARCH_TEMPLATE = """
query SearchSecurityRoles($search: String!) {
  securityRoles(search: $search, per: 50) {
    nodes {
      id
      name
      description
      builtIn
      permissionsJson
      userCount
    }
  }
}
"""

    # ====================
    # Advanced Store Purchase Queries
    # ====================

    STORE_PURCHASES_BY_TYPE_TEMPLATE = """
query GetStorePurchasesByType($purchaseType: StorePurchaseType!) {
  storePurchases(per: 100) {
    nodes {
      id
      createdAt
      purchaseType
      quantity
      expiresAt
      active
    }
  }
}
"""

    ACTIVE_STORE_PURCHASES = """
query GetActiveStorePurchases {
  storePurchases(withCcm: true, per: 100) {
    nodes {
      id
      createdAt
      purchaseType
      quantity
      expiresAt
      active
    }
  }
}
"""

    # ====================
    # Advanced Notification Template Queries
    # ====================

    NOTIFICATION_TEMPLATES_BY_CATEGORY_TEMPLATE = """
query GetNotificationTemplatesByCategory($categoryIds: [Int!]!) {
  notificationTemplates(categoryIds: $categoryIds, per: 100) {
    nodes {
      id
      name
      type
      subject
      from
      fromDisplayName
      languageCode
      category {
        id
        name
      }
      archived
    }
  }
}
"""

    NOTIFICATION_TEMPLATES_BY_TYPE_TEMPLATE = """
query GetNotificationTemplatesByType($type: NotificationTemplateType!) {
  notificationTemplates(type: $type, per: 100) {
    nodes {
      id
      name
      type
      subject
      from
      fromDisplayName
      languageCode
      archived
    }
  }
}
"""

    # ====================
    # Advanced Callback Phishing Queries
    # ====================

    CALLBACK_PHISHING_BY_DIFFICULTY_TEMPLATE = """
query GetCallbackPhishingByDifficulty($difficulty: Int!) {
  callbackPhishingTemplates(difficulty: $difficulty, per: 50) {
    nodes {
      id
      name
      languageCode
      difficulty
      archived
      category {
        id
        name
      }
    }
  }
}
"""

    CALLBACK_PHISHING_BY_TOPIC_TEMPLATE = """
query GetCallbackPhishingByTopic($topicId: Int!) {
  callbackPhishingTemplates(topicId: $topicId, per: 50) {
    nodes {
      id
      name
      languageCode
      difficulty
      archived
      category {
        id
        name
      }
    }
  }
}
"""

    # ====================
    # Advanced Audit Log Queries
    # ====================

    AUDIT_LOGS_LAST_30_DAYS = """
query GetAuditLogsLast30Days {
  auditLogs(timeframe: LAST_30_DAYS, first: 100) {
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

    AUDIT_LOGS_BY_USER_TEMPLATE = """
query GetAuditLogsByUser($userId: Int!) {
  auditLogs(userId: $userId, first: 100, timeframe: LAST_30_DAYS) {
    nodes {
      id
      activity
      objectType
      objectName
      objectId
      createdAt
    }
  }
}
"""

    AUDIT_LOGS_BY_ACTIVITY_TEMPLATE = """
query GetAuditLogsByActivity($activity: String!) {
  auditLogs(activity: $activity, first: 100) {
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

    @classmethod
    def get_all_query_names(cls) -> List[str]:
        """Return list of all query names in this comprehensive library."""
        return [
            name for name in dir(cls)
            if name.isupper() and isinstance(getattr(cls, name), str)
        ]

    @classmethod
    def get_query(cls, name: str) -> Optional[str]:
        """Get a query by name."""
        return getattr(cls, name, None)
