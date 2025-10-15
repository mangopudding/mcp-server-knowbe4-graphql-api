"""Advanced Query Library for KnowBe4 GraphQL MCP Server.

Additional specialized queries for comprehensive coverage.
"""

from typing import List, Optional

class AdvancedQueries:
    """Advanced queries covering notification templates, callback phishing, campaign recipients, and assessments.

    Provides comprehensive coverage of specialized KnowBe4 API features.
    """

    # ====================
    # Notification Templates
    # ====================

    ALL_NOTIFICATION_TEMPLATES = """
query GetAllNotificationTemplates {
  notificationTemplates(per: 50) {
    nodes {
      id
      name
      type
      subject
      from
      fromDisplayName
      languageCode
      archived
      category {
        id
        name
      }
    }
  }
}
"""

    NOTIFICATION_TEMPLATE_CATEGORIES = """
query GetNotificationTemplateCategories {
  notificationTemplateCategories {
    nodes {
      id
      name
      description
    }
  }
}
"""

    NOTIFICATION_TEMPLATE_DETAILS_TEMPLATE = """
query GetNotificationTemplateDetails($templateId: Int!) {
  notificationTemplate(id: $templateId) {
    id
    name
    type
    subject
    from
    fromDisplayName
    replyTo
    replyToDisplayName
    contentHtml
    languageCode
    archived
    hidden
    category {
      id
      name
    }
  }
}
"""

    # ====================
    # Callback Phishing (Vishing)
    # ====================

    ALL_CALLBACK_PHISHING_TEMPLATES = """
query GetAllCallbackPhishingTemplates {
  callbackPhishingTemplates(per: 50) {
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

    CALLBACK_PHISHING_GREETING_TEMPLATES = """
query GetCallbackPhishingGreetingTemplates {
  callbackPhishingGreetingTemplates(per: 50) {
    nodes {
      id
      name
      text
      languageCode
      archived
    }
  }
}
"""

    CALLBACK_PHISHING_RESPONSE_TEMPLATES = """
query GetCallbackPhishingResponseTemplates {
  callbackPhishingResponseTemplates(per: 50) {
    nodes {
      id
      name
      text
      languageCode
      archived
    }
  }
}
"""

    # ====================
    # Campaign Recipients & Results
    # ====================

    PHISHING_CAMPAIGN_RECIPIENTS_TEMPLATE = """
query GetPhishingCampaignRecipients($campaignRunId: Int!) {
  phishingCampaignRecipients(campaignRunId: $campaignRunId, per: 100) {
    nodes {
      id
      user {
        id
        firstName
        lastName
        employeeNumber
        department
      }
      delivered
      opened
      clicked
      clickedCount
      dataEntered
      reported
      bounced
      securityCoachClicked
    }
  }
}
"""

    HIGH_RISK_RECIPIENTS_TEMPLATE = """
query GetHighRiskRecipients($campaignRunId: Int!) {
  phishingCampaignRecipients(
    campaignRunId: $campaignRunId
    clicked: true
    per: 100
  ) {
    nodes {
      id
      user {
        id
        firstName
        lastName
        employeeNumber
        department
        currentRiskScore
      }
      clicked
      clickedCount
      dataEntered
      attachmentOpen
      called
    }
  }
}
"""

    USERS_WHO_REPORTED_TEMPLATE = """
query GetUsersWhoReported($campaignRunId: Int!) {
  phishingCampaignRecipients(
    campaignRunId: $campaignRunId
    reported: true
    per: 100
  ) {
    nodes {
      id
      user {
        id
        firstName
        lastName
        employeeNumber
        department
      }
      reported
      reportedAt
      securityCoachClicked
    }
  }
}
"""

    # ====================
    # Template Management
    # ====================

    PHISHING_TEMPLATE_CATEGORIES = """
query GetPhishingTemplateCategories {
  phishingTemplateCategories {
    nodes {
      id
      name
      description
    }
  }
}
"""

    TEMPLATE_LANGUAGES = """
query GetTemplateLanguages {
  templateLanguages {
    nodes {
      id
      name
      code
    }
  }
}
"""

    TEMPLATE_TOPICS = """
query GetTemplateTopics {
  templateTopics {
    nodes {
      id
      name
    }
  }
}
"""

    PHISHING_TEMPLATES_BY_DIFFICULTY_TEMPLATE = """
query GetPhishingTemplatesByDifficulty($difficulty: Int!) {
  phishingTemplates(difficulty: $difficulty, per: 50) {
    nodes {
      id
      name
      difficulty
      category {
        id
        name
      }
      languageCode
      rating
      archived
    }
  }
}
"""

    PHISHING_TEMPLATES_DETAILED = """
query GetPhishingTemplatesDetailed {
  phishingTemplates(per: 50) {
    nodes {
      id
      name
      difficulty
      category {
        id
        name
      }
      languageCode
      subject
      from
      fromDisplayName
      rating
      archived
      hidden
      isAida
      landingPage {
        id
        name
      }
    }
  }
}
"""

    # ====================
    # Assessments
    # ====================

    ASSESSMENT_DOMAINS = """
query GetAssessmentDomains {
  assessmentDomains {
    nodes {
      id
      domain
      active
    }
  }
}
"""

    ASSESSMENT_RESULTS_TEMPLATE = """
query GetAssessmentResults($assessmentId: Int!) {
  assessmentResults(assessmentId: $assessmentId) {
    nodes {
      id
      score
      completedAt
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

    # ====================
    # Second Chance Detailed
    # ====================

    SECOND_CHANCE_DEVICES = """
query GetSecondChanceDevices {
  secondChanceDevices {
    nodes {
      id
      deviceId
      deviceType
      user {
        id
        firstName
        lastName
        employeeNumber
      }
      lastSeen
      active
    }
  }
}
"""

    SECOND_CHANCE_URLS = """
query GetSecondChanceUrls {
  secondChanceUrls {
    nodes {
      id
      url
      action
      active
    }
  }
}
"""

    SECOND_CHANCE_DOMAINS = """
query GetSecondChanceDomains {
  secondChanceDomains {
    nodes {
      id
      domain
      active
    }
  }
}
"""

    SECOND_CHANCE_POST_ACTIONS = """
query GetSecondChancePostActions {
  secondChancePostActions {
    nodes {
      id
      actionType
      actionValue
      createdAt
    }
  }
}
"""

    SECOND_CHANCE_USERS = """
query GetSecondChanceUsers {
  secondChanceUsers(per: 100) {
    nodes {
      id
      user {
        id
        firstName
        lastName
        employeeNumber
        department
      }
      enrolledAt
      reportsCount
      lastReportAt
    }
  }
}
"""

    # ====================
    # Reporting & Analytics
    # ====================

    REPORT_CATEGORIES = """
query GetReportCategories {
  reportCategories {
    nodes {
      id
      name
      description
    }
  }
}
"""

    REPORT_PERMISSION_GROUPS_TEMPLATE = """
query GetReportPermissionGroups($reportId: Int!) {
  reportPermissionGroups(reportId: $reportId) {
    nodes {
      id
      name
      memberCount
    }
  }
}
"""

    # ====================
    # LDAP Sync Details
    # ====================

    LDAP_SYNC_REPORT_DETAILS_TEMPLATE = """
query GetLDAPSyncReportDetails($reportId: Int!) {
  ldapSyncReport(id: $reportId) {
    id
    createdAt
    status
    usersCreated
    usersUpdated
    usersArchived
    errors
  }
}
"""

    LDAP_SYNC_REPORT_ITEMS_TEMPLATE = """
query GetLDAPSyncReportItems($reportId: Int!) {
  ldapSyncReportItems(syncReportId: $reportId, per: 100) {
    nodes {
      id
      action
      userName
      userEmail
      status
      error
    }
  }
}
"""

    # ====================
    # Email Configuration
    # ====================

    DKIM_CONFIGS = """
query GetDKIMConfigs {
  account {
    id
    allowedDomains {
      nodes {
        id
        name
        isPrimary
        verificationStatus
      }
    }
  }
}
"""

    DMI_CONFIGS = """
query GetDMIConfigs {
  dmiConfigs {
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
    # User Timeline & Activity
    # ====================

    USER_TIMELINE_TEMPLATE = """
query GetUserTimeline($userId: Int!) {
  userTimeline(userId: $userId) {
    events {
      id
      eventType
      eventDate
      description
      details
    }
  }
}
"""

    USER_BY_EMAIL_TEMPLATE = """
query GetUserByEmail($email: String!) {
  userByEmail(email: $email) {
    id
    firstName
    lastName
    employeeNumber
    jobTitle
    department
    division
    location
    status
    currentRiskScore
    phishPronePercentage
    admin
    groups {
      nodes {
        id
        name
      }
    }
  }
}
"""

    # ====================
    # Physical QR Templates
    # ====================

    PHYSICAL_QR_TEMPLATES = """
query GetPhysicalQRTemplates {
  physicalQrTemplates(per: 50) {
    nodes {
      id
      name
      languageCode
      archived
      category {
        id
        name
      }
    }
  }
}
"""

    PHYSICAL_QR_CAMPAIGN_RESULTS_TEMPLATE = """
query GetPhysicalQRCampaignResults($campaignId: Int!) {
  physicalQrCampaignResults(campaignId: $campaignId, per: 100) {
    nodes {
      id
      location {
        id
        name
      }
      scannedCount
      dataEnteredCount
      reportedCount
    }
  }
}
"""

    # ====================
    # Advanced Risk Analysis
    # ====================

    USERS_BY_RISK_RANGE_TEMPLATE = """
query GetUsersByRiskRange($minRisk: Float!, $maxRisk: Float!) {
  users(per: 100) {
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

    GROUPS_BY_RISK_RANGE = """
query GetGroupsByRiskRange {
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

    # ====================
    # Environment & Configuration
    # ====================

    ENVIRONMENT_QUESTIONNAIRE = """
query GetEnvironmentQuestionnaire {
  environmentQuestionnaire {
    id
    completed
    questions {
      id
      questionText
      answer
    }
  }
}
"""

    ENVIRONMENT_SURVEY_QUESTIONNAIRE = """
query GetEnvironmentSurveyQuestionnaire {
  environmentSurveyQuestionnaire {
    id
    completed
    questions {
      id
      questionText
      answer
    }
  }
}
"""

    # ====================
    # Custom Event Types
    # ====================

    CUSTOM_EVENT_TYPES = """
query GetCustomEventTypes {
  customEventTypesAndSources {
    eventTypes
    sources
  }
}
"""

    # ====================
    # ASAP Program
    # ====================

    ASAP_PROGRAM = """
query GetASAPProgram {
  asapProgram {
    id
    name
    description
    active
    enrolledUsers
  }
}
"""

    # ====================
    # API Tokens
    # ====================

    ALL_API_TOKENS = """
query GetAllAPITokens {
  apiTokens(per: 50) {
    nodes {
      id
      name
      createdAt
      lastUsedAt
      expiresAt
      scopes
    }
  }
}
"""

    @classmethod
    def get_all_query_names(cls) -> List[str]:
        """Return list of all query names in this advanced library."""
        return [
            name for name in dir(cls)
            if name.isupper() and isinstance(getattr(cls, name), str)
        ]

    @classmethod
    def get_query(cls, name: str) -> Optional[str]:
        """Get a query by name."""
        return getattr(cls, name, None)
