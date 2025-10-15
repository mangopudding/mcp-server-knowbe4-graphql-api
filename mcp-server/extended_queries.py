"""Extended Query Library for KnowBe4 GraphQL MCP Server.

Additional pre-optimized queries discovered from schema analysis.
"""

from typing import List, Optional

class ExtendedQueries:
    """Extended library of GraphQL queries based on comprehensive schema analysis.

    These queries complement the base query_library.py.
    """

    # ====================
    # Phishing Campaign Runs
    # ====================

    RECENT_PHISHING_RUNS = """
query GetRecentPhishingRuns {
  phishingCampaignRuns(per: 20) {
    nodes {
      id
      createdAt
      completedAt
      recipientCount
      phishPronePercentage
      campaign {
        id
        name
      }
      phishingTemplate {
        id
        name
      }
    }
  }
}
"""

    PHISHING_RUN_DETAILS_TEMPLATE = """
query GetPhishingRunDetails($runId: Int!) {
  phishingCampaignRun(id: $runId) {
    id
    createdAt
    completedAt
    recipientCount
    phishPronePercentage
    duration
    campaign {
      id
      name
      campaignType
    }
    phishingTemplate {
      id
      name
    }
    landingPage {
      id
      name
    }
  }
}
"""

    # ====================
    # Store Purchases & Licensing
    # ====================

    STORE_PURCHASES = """
query GetStorePurchases {
  storePurchases(per: 50) {
    nodes {
      id
      createdAt
      purchaseType
      quantity
      expiresAt
    }
  }
}
"""

    # ====================
    # Security Roles
    # ====================

    ALL_SECURITY_ROLES = """
query GetAllSecurityRoles {
  securityRoles {
    nodes {
      id
      name
      description
      builtIn
      permissionsJson
    }
  }
}
"""

    # ====================
    # Landing Pages & Templates
    # ====================

    ALL_LANDING_PAGES = """
query GetAllLandingPages {
  landingPages(per: 50) {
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

    PHISHING_TEMPLATES = """
query GetPhishingTemplates {
  phishingTemplates(per: 50) {
    nodes {
      id
      name
      category {
        id
        name
      }
      language
      difficulty
      active
    }
  }
}
"""

    LANDING_PAGE_CATEGORIES = """
query GetLandingPageCategories {
  landingPageCategories {
    nodes {
      id
      name
      description
    }
  }
}
"""

    # ====================
    # Domains & Email Configuration
    # ====================

    ALLOWED_DOMAINS = """
query GetAllowedDomains {
  allowedDomains {
    nodes {
      id
      name
      isPrimary
      verificationStatus
    }
  }
}
"""

    PHISH_DOMAINS = """
query GetPhishDomains {
  phishDomains {
    nodes {
      id
      domain
      active
      dkimValidated
    }
  }
}
"""

    LANDING_DOMAINS = """
query GetLandingDomains {
  landingDomains {
    nodes {
      id
      domain
      active
      isDefault
    }
  }
}
"""

    # ====================
    # IP Ranges
    # ====================

    ALL_IP_RANGES = """
query GetAllIPRanges {
  ipRanges {
    nodes {
      id
      startIpAddress
      endIpAddress
      comment
      active
    }
  }
}
"""

    # ====================
    # Policies
    # ====================

    ALL_POLICIES = """
query GetAllPolicies {
  policies(per: 50) {
    nodes {
      id
      name
      language
      active
      requireAcknowledgement
      publishedAt
    }
  }
}
"""

    # ====================
    # Advanced User Queries
    # ====================

    USERS_WITH_CUSTOM_FIELDS = """
query GetUsersWithCustomFields {
  users(per: 100) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      customField1
      customField2
      customField3
      customField4
      department
      location
      division
    }
  }
}
"""

    ADMIN_USERS = """
query GetAdminUsers {
  users(adminType: ADMIN, per: 50) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      admin
      securityRoles {
        nodes {
          id
          name
        }
      }
    }
  }
}
"""

    ARCHIVED_USERS = """
query GetArchivedUsers {
  users(status: ARCHIVED, per: 100) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      archived
      archivedAt
    }
  }
}
"""

    # ====================
    # Training Content
    # ====================

    TRAINING_ENROLLMENTS_BY_STATUS_TEMPLATE = """
query GetTrainingEnrollmentsByStatus($status: EnrollmentStatus!) {
  enrollments(status: $status, per: 100) {
    nodes {
      id
      completionStatus
      createdAt
      expiresAt
      pastDue
      score
      user {
        id
        firstName
        lastName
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
    # Advanced Risk Analysis
    # ====================

    RISK_SCORE_HISTORY_TEMPLATE = """
query GetRiskScoreHistory($userId: Int!) {
  riskScoreHistories(userId: $userId, limit: 12) {
    nodes {
      date
      riskScore
      phishPronePercentage
    }
  }
}
"""

    GROUP_RISK_HISTORY_TEMPLATE = """
query GetGroupRiskScoreHistory($groupId: Int!) {
  groupRiskScoreHistories(groupId: $groupId, limit: 12) {
    nodes {
      date
      riskScore
      phishPronePercentage
    }
  }
}
"""

    ACCOUNT_RISK_HISTORY = """
query GetAccountRiskScoreHistory {
  account {
    accountRiskScoreHistories(fullHistory: false) {
      date
      riskScore
      phishPronePercentage
    }
  }
}
"""

    # ====================
    # USB & Physical Security
    # ====================

    USB_CAMPAIGNS = """
query GetUSBCampaigns {
  usbCampaigns {
    nodes {
      id
      name
      active
      createdAt
    }
  }
}
"""

    PHYSICAL_QR_CAMPAIGNS = """
query GetPhysicalQRCampaigns {
  physicalQrCampaigns {
    nodes {
      id
      name
      active
      createdAt
    }
  }
}
"""

    # ====================
    # Second Chance (Phish Alert Button)
    # ====================

    SECOND_CHANCE_OVERVIEW = """
query GetSecondChanceOverview {
  secondChanceOverview {
    totalUsers
    usersWithPab
    usersWithoutPab
    reportsLast30Days
    topReporters {
      id
      firstName
      lastName
      reportCount
    }
  }
}
"""

    SECOND_CHANCE_SETTINGS = """
query GetSecondChanceSettings {
  secondChanceSettings {
    enabled
    allowReporting
    quarantineEmails
    actionOnReport
  }
}
"""

    # ====================
    # Audit & Compliance
    # ====================

    AUDIT_LOGS_BY_TYPE_TEMPLATE = """
query GetAuditLogsByType($objectType: String!) {
  auditLogs(objectType: $objectType, first: 50) {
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

    RECENT_USER_ACTIVITY_TEMPLATE = """
query GetRecentUserActivity($userId: Int!) {
  auditLogs(userId: $userId, first: 50) {
    nodes {
      id
      activity
      objectType
      objectName
      createdAt
    }
  }
}
"""

    # ====================
    # LDAP Integration
    # ====================

    LDAP_SYNC_REPORTS = """
query GetLDAPSyncReports {
  ldapSyncReports {
    nodes {
      id
      createdAt
      status
      usersCreated
      usersUpdated
      usersArchived
    }
  }
}
"""

    # ====================
    # Assessment & Surveys
    # ====================

    ASSESSMENT_INDUSTRY_BENCHMARKS = """
query GetAssessmentIndustryBenchmarks {
  assessmentIndustryBenchmarks {
    nodes {
      industryName
      averageScore
      participantCount
    }
  }
}
"""

    # ====================
    # Advanced Campaign Analysis
    # ====================

    CAMPAIGN_PERFORMANCE_COMPARISON = """
query GetCampaignPerformanceComparison {
  phishingCampaigns(per: 20) {
    nodes {
      id
      name
      campaignType
      phishingCampaignRunCount
      lastRun {
        recipientCount
        phishPronePercentage
        completedAt
      }
    }
  }
}
"""

    TRAINING_COMPLETION_STATUS = """
query GetTrainingCompletionStatus {
  trainingCampaigns(filter: ACTIVE) {
    nodes {
      id
      name
      totalUsers
      percentComplete
      startsAt
      endsAt
      enrollmentDuration
      enrollmentDurationType
    }
  }
}
"""

    # ====================
    # Group Management
    # ====================

    GROUPS_WITH_MEMBERS_TEMPLATE = """
query GetGroupWithMembers($groupId: Int!) {
  group(id: $groupId) {
    id
    name
    memberCount
    groupType
    status
    riskScore
  }
  users(groupId: $groupId, per: 100) {
    nodes {
      id
      firstName
      lastName
      employeeNumber
      currentRiskScore
    }
  }
}
"""

    EMPTY_GROUPS = """
query GetEmptyGroups {
  groups(per: 100) {
    nodes {
      id
      name
      memberCount
      status
    }
  }
}
"""

    @classmethod
    def get_all_query_names(cls) -> List[str]:
        """Return list of all query names in this extended library."""
        return [
            name for name in dir(cls)
            if name.isupper() and isinstance(getattr(cls, name), str)
        ]

    @classmethod
    def get_query(cls, name: str) -> Optional[str]:
        """Get a query by name."""
        return getattr(cls, name, None)
