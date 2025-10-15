"""Topic definitions for query discovery.

This module contains mappings from topics to relevant queries and clarifying questions.
Used by the discover_queries() tool to help users find appropriate queries.
"""

from typing import Dict, List, Any


TOPIC_MAP: Dict[str, Dict[str, Any]] = {
    "training": {
        "queries": [
            {
                "name": "ACTIVE_TRAINING_CAMPAIGNS",
                "description": "All active training campaigns with status and completion",
                "use_when": "User wants to see current training campaigns",
                "example": "get_quick_query('ACTIVE_TRAINING_CAMPAIGNS')"
            },
            {
                "name": "LOW_COMPLETION_TRAINING",
                "description": "Training campaigns with completion statistics",
                "use_when": "User wants to find training with low completion rates",
                "example": "get_quick_query('LOW_COMPLETION_TRAINING')"
            },
            {
                "name": "TRAINING_COMPLETION_STATUS",
                "description": "Detailed completion statistics for all training",
                "use_when": "User wants comprehensive completion metrics",
                "example": "get_quick_query('TRAINING_COMPLETION_STATUS')"
            },
            {
                "name": "INCOMPLETE_ENROLLMENTS_TEMPLATE",
                "description": "Users who haven't completed specific training",
                "use_when": "User wants to see who needs to complete training",
                "requires": ["campaignId"],
                "example": "get_quick_query('INCOMPLETE_ENROLLMENTS_TEMPLATE', variables={'campaignId': 3095159})",
                "get_campaignId_from": "Use ACTIVE_TRAINING_CAMPAIGNS first to find the campaign ID, then use this query"
            },
            {
                "name": "ENROLLMENTS_PAST_DUE",
                "description": "All past due training enrollments",
                "use_when": "User wants to see overdue training",
                "example": "get_quick_query('ENROLLMENTS_PAST_DUE')"
            }
        ],
        "clarifying_questions": [
            "Would you like to see all active training campaigns?",
            "Are you looking for training with low completion rates?",
            "Do you want to see users with past due training?",
            "Are you looking for completion statistics?",
            "Do you need information about a specific training campaign?"
        ]
    },
    "users": {
        "queries": [
            {
                "name": "ALL_ACTIVE_USERS",
                "description": "List all active users",
                "use_when": "User wants general user list"
            },
            {
                "name": "HIGH_RISK_USERS",
                "description": "Users with highest security risk scores",
                "use_when": "User is concerned about security risk"
            },
            {
                "name": "FIND_USER_TEMPLATE",
                "description": "Search for specific user by name",
                "use_when": "User is looking for someone specific",
                "requires": ["searchTerm"]
            },
            {
                "name": "USER_DETAILS_TEMPLATE",
                "description": "Detailed info for specific user",
                "use_when": "User wants details about one user",
                "requires": ["userId"]
            },
            {
                "name": "USERS_WITH_CUSTOM_FIELDS",
                "description": "Users including custom field data",
                "use_when": "User needs custom field information"
            },
            {
                "name": "ADMIN_USERS",
                "description": "All administrative users and their roles",
                "use_when": "User wants to see administrators"
            },
            {
                "name": "ARCHIVED_USERS",
                "description": "All archived/inactive users",
                "use_when": "User wants to see former users"
            }
        ],
        "clarifying_questions": [
            "Do you want to see all active users?",
            "Are you looking for high-risk users specifically?",
            "Do you want to search for a specific user by name?",
            "Are you interested in administrative users?",
            "Do you need archived/inactive user data?"
        ]
    },
    "security": {
        "queries": [
            {
                "name": "ORGANIZATION_RISK_SCORE",
                "description": "Overall organizational risk metrics",
                "use_when": "User wants big picture security status"
            },
            {
                "name": "HIGH_RISK_USERS",
                "description": "Users with highest risk scores",
                "use_when": "User wants to see who's most at risk"
            },
            {
                "name": "ACTIVE_PHISHING_CAMPAIGNS",
                "description": "Currently running phishing simulations",
                "use_when": "User wants to see phishing tests"
            },
            {
                "name": "INDUSTRY_BENCHMARKS",
                "description": "Compare risk scores to industry benchmarks",
                "use_when": "User wants to see how they compare to peers"
            },
            {
                "name": "SECURITY_SETTINGS",
                "description": "Account security configuration (MFA, SAML, LDAP)",
                "use_when": "User wants security settings info"
            }
        ],
        "clarifying_questions": [
            "Would you like an overall risk score summary?",
            "Do you want to see your highest-risk users?",
            "Are you interested in active phishing campaigns?",
            "Would you like to compare with industry benchmarks?",
            "Do you want to review security settings?"
        ]
    },
    "phishing": {
        "queries": [
            {
                "name": "ACTIVE_PHISHING_CAMPAIGNS",
                "description": "Currently active phishing simulations",
                "use_when": "User wants to see current campaigns"
            },
            {
                "name": "RECENT_PHISHING_RUNS",
                "description": "Recent phishing test results",
                "use_when": "User wants to see recent performance"
            },
            {
                "name": "CAMPAIGN_PERFORMANCE_COMPARISON",
                "description": "Compare performance across campaigns",
                "use_when": "User wants to compare campaign effectiveness"
            },
            {
                "name": "PHISHING_TEMPLATES",
                "description": "All available phishing email templates",
                "use_when": "User wants to see template library"
            },
            {
                "name": "PHISHING_RUN_DETAILS_TEMPLATE",
                "description": "Detailed info for specific phishing run",
                "use_when": "User wants details on a specific run",
                "requires": ["runId"]
            }
        ],
        "clarifying_questions": [
            "Do you want to see active phishing campaigns?",
            "Are you looking for recent phishing test results?",
            "Would you like to compare campaign performance?",
            "Are you interested in phishing email templates?",
            "Do you need details for a specific phishing run?"
        ]
    },
    "dashboard": {
        "queries": [
            {
                "name": "TENANT_INFO",
                "description": "Complete tenant information with risk metrics",
                "use_when": "User wants overall account overview"
            },
            {
                "name": "ORGANIZATION_RISK_SCORE",
                "description": "Security-focused dashboard with risk metrics",
                "use_when": "User wants security overview"
            },
            {
                "name": "ACTIVE_TRAINING_CAMPAIGNS",
                "description": "Training-focused dashboard",
                "use_when": "User wants training overview"
            },
            {
                "name": "ACTIVE_PHISHING_CAMPAIGNS",
                "description": "Phishing-focused dashboard",
                "use_when": "User wants phishing overview"
            }
        ],
        "clarifying_questions": [
            "Would you like a complete account overview?",
            "Do you want a security-focused dashboard?",
            "Are you looking for a training overview?",
            "Would you like a phishing campaign overview?"
        ]
    },
    "groups": {
        "queries": [
            {
                "name": "ALL_GROUPS",
                "description": "List all groups with member counts",
                "use_when": "User wants to see all groups"
            },
            {
                "name": "GROUPS_WITH_RISK_SCORES",
                "description": "Groups with risk score data",
                "use_when": "User wants risk analysis by group"
            },
            {
                "name": "GROUPS_WITH_HIGH_RISK",
                "description": "Groups sorted by highest risk",
                "use_when": "User wants to find high-risk groups"
            },
            {
                "name": "EMPTY_GROUPS",
                "description": "Groups with no members",
                "use_when": "User wants to find empty groups"
            },
            {
                "name": "GROUPS_WITH_MEMBERS_TEMPLATE",
                "description": "Group details and member list",
                "use_when": "User wants details on specific group",
                "requires": ["groupId"]
            }
        ],
        "clarifying_questions": [
            "Do you want to see all groups?",
            "Are you looking for groups with risk scores?",
            "Do you want to find high-risk groups?",
            "Are you looking for empty groups to clean up?",
            "Do you need details on a specific group?"
        ]
    },
    "audit": {
        "queries": [
            {
                "name": "RECENT_AUDIT_LOGS",
                "description": "Recent audit log entries (last 7 days)",
                "use_when": "User wants recent activity"
            },
            {
                "name": "AUDIT_LOGS_LAST_30_DAYS",
                "description": "Audit logs from last 30 days",
                "use_when": "User wants broader timeframe"
            },
            {
                "name": "AUDIT_LOGS_BY_TYPE_TEMPLATE",
                "description": "Filter audit logs by object type",
                "use_when": "User wants specific type of changes",
                "requires": ["objectType"]
            },
            {
                "name": "AUDIT_LOGS_BY_USER_TEMPLATE",
                "description": "Activity for specific user",
                "use_when": "User wants to audit a specific user",
                "requires": ["userId"]
            },
            {
                "name": "AUDIT_LOGS_BY_ACTIVITY_TEMPLATE",
                "description": "Filter by activity type",
                "use_when": "User wants specific types of actions",
                "requires": ["activity"]
            }
        ],
        "clarifying_questions": [
            "Do you want recent audit logs (last 7 days)?",
            "Would you like a broader timeframe (last 30 days)?",
            "Are you looking for a specific type of change?",
            "Do you want to audit a specific user's actions?",
            "Are you interested in specific activity types?"
        ]
    },
    "templates": {
        "queries": [
            {
                "name": "PHISHING_TEMPLATES",
                "description": "All phishing email templates",
                "use_when": "User wants phishing templates"
            },
            {
                "name": "NOTIFICATION_TEMPLATES",
                "description": "All notification templates",
                "use_when": "User wants notification templates"
            },
            {
                "name": "CALLBACK_PHISHING_TEMPLATES",
                "description": "Callback/vishing templates",
                "use_when": "User wants vishing templates"
            },
            {
                "name": "PHYSICAL_QR_TEMPLATES",
                "description": "Physical QR code templates",
                "use_when": "User wants QR templates"
            },
            {
                "name": "ALL_LANDING_PAGES",
                "description": "All landing page templates",
                "use_when": "User wants landing pages"
            },
            {
                "name": "TEMPLATE_LANGUAGES",
                "description": "Available template languages",
                "use_when": "User needs language options"
            },
            {
                "name": "TEMPLATE_TOPICS",
                "description": "Available template topics/themes",
                "use_when": "User wants topic categories"
            }
        ],
        "clarifying_questions": [
            "Are you looking for phishing email templates?",
            "Do you want notification templates?",
            "Are you interested in callback/vishing templates?",
            "Do you need physical QR code templates?",
            "Are you looking for landing page templates?",
            "Do you want to see available languages or topics?"
        ]
    },
    "enrollments": {
        "queries": [
            {
                "name": "USER_ENROLLMENTS_TEMPLATE",
                "description": "All enrollments for a specific user",
                "use_when": "User wants to see one user's training",
                "requires": ["userId"],
                "example": "get_quick_query('USER_ENROLLMENTS_TEMPLATE', variables={'userId': 12345})",
                "get_userId_from": "Use FIND_USER_TEMPLATE or ALL_ACTIVE_USERS to find the user ID first"
            },
            {
                "name": "INCOMPLETE_ENROLLMENTS_TEMPLATE",
                "description": "Incomplete enrollments for campaign",
                "use_when": "User wants to see who hasn't completed",
                "requires": ["campaignId"],
                "example": "get_quick_query('INCOMPLETE_ENROLLMENTS_TEMPLATE', variables={'campaignId': 3095159})",
                "get_campaignId_from": "Use ACTIVE_TRAINING_CAMPAIGNS or LOW_COMPLETION_TRAINING to find the campaign ID first"
            },
            {
                "name": "ENROLLMENTS_PAST_DUE",
                "description": "All past due enrollments",
                "use_when": "User wants overdue training",
                "example": "get_quick_query('ENROLLMENTS_PAST_DUE')"
            },
            {
                "name": "ENROLLMENTS_BY_CAMPAIGN_TEMPLATE",
                "description": "All enrollments for a campaign",
                "use_when": "User wants campaign enrollment details",
                "requires": ["trainingCampaignId"],
                "example": "get_quick_query('ENROLLMENTS_BY_CAMPAIGN_TEMPLATE', variables={'trainingCampaignId': 3095159})",
                "get_trainingCampaignId_from": "Use ACTIVE_TRAINING_CAMPAIGNS to find the campaign ID first"
            },
            {
                "name": "TRAINING_ENROLLMENTS_BY_STATUS_TEMPLATE",
                "description": "Filter enrollments by status",
                "use_when": "User wants specific status",
                "requires": ["status"],
                "example": "get_quick_query('TRAINING_ENROLLMENTS_BY_STATUS_TEMPLATE', variables={'status': 'INCOMPLETE'})",
                "get_status_from": "Use get_enum_values('EnrollmentStatuses') to see valid status values"
            }
        ],
        "clarifying_questions": [
            "Do you want enrollments for a specific user?",
            "Are you looking for incomplete enrollments?",
            "Do you want to see past due enrollments?",
            "Are you interested in a specific campaign's enrollments?",
            "Do you want to filter by enrollment status?"
        ]
    },
    "account": {
        "queries": [
            {
                "name": "TENANT_INFO",
                "description": "Comprehensive tenant/account information",
                "use_when": "User wants account overview"
            },
            {
                "name": "SECURITY_SETTINGS",
                "description": "Account security settings",
                "use_when": "User wants security configuration"
            },
            {
                "name": "ACCOUNT_RISK_HISTORY",
                "description": "Risk score history over time",
                "use_when": "User wants historical risk data"
            },
            {
                "name": "ACTIVE_USER_COUNT",
                "description": "User count and license info",
                "use_when": "User wants user statistics"
            }
        ],
        "clarifying_questions": [
            "Do you want overall account information?",
            "Are you interested in security settings?",
            "Would you like risk score history?",
            "Do you need user count and license info?"
        ]
    }
}
