"""Pattern definitions for query suggestion.

This module contains all regex patterns used to match user questions to appropriate queries.
Patterns are organized by category for maintainability.
"""

from typing import List, Dict, Any


# Training completion patterns (high priority)
TRAINING_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(who|which|list|show).*(not completed|haven't completed|incomplete|didn't complete|need to complete)",
        "query": "INCOMPLETE_ENROLLMENTS_TEMPLATE",
        "confidence": "high",
        "variables": ["campaignId"],
        "get_variables_from": {
            "campaignId": "First call ACTIVE_TRAINING_CAMPAIGNS to find the campaign name in the question, then use its ID"
        },
        "reasoning": "Question asks about incomplete/not completed training",
        "workflow": [
            "1. Call ACTIVE_TRAINING_CAMPAIGNS to get campaign list",
            "2. Find campaign matching name in question (e.g., 'NXTThingRPO Managers')",
            "3. Use campaign ID in INCOMPLETE_ENROLLMENTS_TEMPLATE"
        ],
        "fallback": ["ENROLLMENTS_PAST_DUE", "TRAINING_COMPLETION_STATUS"]
    },
    {
        "pattern": r"(past due|overdue|late|behind).*(training|enrollment)",
        "query": "ENROLLMENTS_PAST_DUE",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about overdue/past due training",
        "fallback": ["INCOMPLETE_ENROLLMENTS_TEMPLATE"]
    },
    {
        "pattern": r"(active|current|running).*(training|campaign)",
        "query": "ACTIVE_TRAINING_CAMPAIGNS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about active training campaigns",
        "fallback": ["TRAINING_COMPLETION_STATUS", "LOW_COMPLETION_TRAINING"]
    },
    {
        "pattern": r"(training|campaign).*(status|progress|completion)",
        "query": "TRAINING_COMPLETION_STATUS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about training status or completion metrics",
        "fallback": ["ACTIVE_TRAINING_CAMPAIGNS", "LOW_COMPLETION_TRAINING"]
    },
    {
        "pattern": r"(low|poor).*(completion|complete)",
        "query": "LOW_COMPLETION_TRAINING",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about training with low completion rates",
        "fallback": ["TRAINING_COMPLETION_STATUS"]
    }
]


# User risk patterns
USER_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(high|highest|top|most).*(risk|risky).*(user|people|employee)",
        "query": "HIGH_RISK_USERS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about users with high security risk",
        "fallback": ["ORGANIZATION_RISK_SCORE", "GROUPS_WITH_HIGH_RISK"]
    },
    {
        "pattern": r"(find|search|look for|locate).*(user|person|employee)",
        "query": "FIND_USER_TEMPLATE",
        "confidence": "high",
        "variables": ["searchTerm"],
        "get_variables_from": {
            "searchTerm": "Extract the name from the question (e.g., 'John Smith')"
        },
        "reasoning": "Question asks to find a specific user by name",
        "fallback": ["ALL_ACTIVE_USERS"]
    },
    {
        "pattern": r"(all|list).*(user|people|employee)",
        "query": "ALL_ACTIVE_USERS",
        "confidence": "medium",
        "variables": [],
        "reasoning": "Question asks for all users",
        "fallback": ["HIGH_RISK_USERS"]
    }
]


# Phishing patterns
PHISHING_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(active|current|running).*(phish|simulation)",
        "query": "ACTIVE_PHISHING_CAMPAIGNS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about active phishing campaigns",
        "fallback": ["RECENT_PHISHING_RUNS"]
    },
    {
        "pattern": r"(recent|latest).*(phish|simulation)",
        "query": "RECENT_PHISHING_RUNS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about recent phishing test results",
        "fallback": ["ACTIVE_PHISHING_CAMPAIGNS", "CAMPAIGN_PERFORMANCE_COMPARISON"]
    }
]


# Security/risk patterns
SECURITY_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(organization|company|overall|our).*(risk|security|score)",
        "query": "ORGANIZATION_RISK_SCORE",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about organization-wide risk metrics",
        "fallback": ["HIGH_RISK_USERS", "INDUSTRY_BENCHMARKS"]
    },
    {
        "pattern": r"(compare|benchmark|industry)",
        "query": "INDUSTRY_BENCHMARKS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks to compare with industry benchmarks",
        "fallback": ["ORGANIZATION_RISK_SCORE"]
    }
]


# Account/tenant patterns
ACCOUNT_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(tenant|account|my).*(info|details|about)",
        "query": "TENANT_INFO",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about tenant/account information",
        "fallback": ["SECURITY_SETTINGS", "ACTIVE_USER_COUNT"]
    }
]


# Group patterns
GROUP_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(all|list).*(group)",
        "query": "ALL_GROUPS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks for all groups",
        "fallback": ["GROUPS_WITH_RISK_SCORES"]
    },
    {
        "pattern": r"(group).*(risk|score)",
        "query": "GROUPS_WITH_RISK_SCORES",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about groups with risk scores",
        "fallback": ["GROUPS_WITH_HIGH_RISK", "ALL_GROUPS"]
    }
]


# Audit log patterns
AUDIT_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(recent|latest).*(audit|log|activity)",
        "query": "RECENT_AUDIT_LOGS",
        "confidence": "high",
        "variables": [],
        "reasoning": "Question asks about recent audit logs",
        "fallback": ["AUDIT_LOGS_LAST_30_DAYS"]
    }
]


# Enrollment patterns
ENROLLMENT_PATTERNS: List[Dict[str, Any]] = [
    {
        "pattern": r"(user|person|employee).*(training|enrollment)",
        "query": "USER_ENROLLMENTS_TEMPLATE",
        "confidence": "medium",
        "variables": ["userId"],
        "get_variables_from": {
            "userId": "Use FIND_USER_TEMPLATE to find the user first, then use their ID"
        },
        "reasoning": "Question asks about a specific user's training",
        "fallback": ["ACTIVE_TRAINING_CAMPAIGNS"]
    }
]


# Topic keywords for fallback suggestion
TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "training": ["training", "campaign", "course", "completion", "enrollment"],
    "users": ["user", "people", "employee", "person"],
    "security": ["risk", "security", "threat", "phish"],
    "phishing": ["phish", "simulation", "test"],
    "groups": ["group", "team", "department"],
    "audit": ["audit", "log", "activity", "history"]
}
