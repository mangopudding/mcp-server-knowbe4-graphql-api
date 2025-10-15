"""Result formatting utilities for query responses.

Week 3 Refactoring:
- Extracted from main.py lines 1265-1846
- Provides smart summaries and question-aware formatting for query results
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


def format_smart_summary(data: Dict[str, Any], query_type: str) -> Dict[str, Any]:
    """Create human-friendly summary with drill-down options (Progressive Disclosure).

    Args:
        data: Raw query result.
        query_type: Type of query (e.g., HIGH_RISK_USERS, ACTIVE_TRAINING_CAMPAIGNS).

    Returns:
        Formatted summary with key highlights and drill-down options.
    """
    summary_formatters = {
        "HIGH_RISK_USERS": lambda d: {
            "summary_title": "High Risk Users Overview",
            "total_count": len(d.get("users", {}).get("nodes", [])),
            "top_3_risks": [
                {
                    "name": f"{u.get('firstName', '')} {u.get('lastName', '')}".strip(),
                    "risk_score": u.get("currentRiskScore", "N/A"),
                    "id": u.get("id")
                }
                for u in d.get("users", {}).get("nodes", [])[:3]
            ] if d.get("users", {}).get("nodes") else [],
            "key_insight": f"Found {len(d.get('users', {}).get('nodes', []))} users with elevated security risk",
            "drill_down_options": [
                "View complete list of all high-risk users",
                "Get detailed info for specific user",
                "View risk score distribution"
            ],
            "suggested_actions": [
                "Review training completion for high-risk users",
                "Check recent phishing simulation results",
                "Assign additional security training"
            ]
        },
        "ACTIVE_TRAINING_CAMPAIGNS": lambda d: {
            "summary_title": "Active Training Campaigns",
            "total_count": d.get("trainingCampaigns", {}).get("totalCount", 0),
            "campaigns_summary": [
                {
                    "name": c.get("name"),
                    "completion": f"{c.get('percentComplete', 0)}%",
                    "enrolled": c.get("totalUsers", 0),
                    "id": c.get("id")
                }
                for c in d.get("trainingCampaigns", {}).get("nodes", [])[:5]
            ],
            "key_insight": f"{d.get('trainingCampaigns', {}).get('totalCount', 0)} training campaigns currently active",
            "drill_down_options": [
                "View incomplete enrollments for specific campaign",
                "See past due enrollments",
                "View detailed campaign statistics"
            ],
            "suggested_actions": [
                "Follow up on low-completion campaigns",
                "Send reminders for past due enrollments",
                "Review campaign effectiveness"
            ]
        },
        "ORGANIZATION_RISK_SCORE": lambda d: {
            "summary_title": "Organization Security Posture",
            "overall_risk": d.get("account", {}).get("latestRiskScore", "N/A"),
            "phish_prone_percentage": f"{d.get('account', {}).get('phishPronePercentage', 'N/A')}%",
            "trend": "Improving" if d.get("account", {}).get("riskScoreTrend") == "down" else "Needs Attention",
            "key_metrics": {
                "risk_score": d.get("account", {}).get("latestRiskScore"),
                "phish_prone": d.get("account", {}).get("phishPronePercentage"),
                "total_users": d.get("account", {}).get("totalUsers")
            },
            "key_insight": f"Organization risk score: {d.get('account', {}).get('latestRiskScore', 'N/A')} with {d.get('account', {}).get('phishPronePercentage', 'N/A')}% phish-prone users",
            "drill_down_options": [
                "View high-risk users",
                "Compare with industry benchmarks",
                "View risk score history"
            ],
            "suggested_actions": [
                "Target training for phish-prone users",
                "Run additional phishing simulations",
                "Review security awareness program effectiveness"
            ]
        },
        "ACTIVE_PHISHING_CAMPAIGNS": lambda d: {
            "summary_title": "Active Phishing Simulations",
            "total_count": d.get("phishingCampaigns", {}).get("totalCount", 0),
            "campaigns_summary": [
                {
                    "name": c.get("name"),
                    "active": c.get("active", False),
                    "id": c.get("id")
                }
                for c in d.get("phishingCampaigns", {}).get("nodes", [])[:5]
            ],
            "key_insight": f"{d.get('phishingCampaigns', {}).get('totalCount', 0)} phishing campaigns currently running",
            "drill_down_options": [
                "View recent phishing test results",
                "See campaign performance comparison",
                "View phishing templates"
            ],
            "suggested_actions": [
                "Review click rates and failure patterns",
                "Identify users who need additional training",
                "Analyze template effectiveness"
            ]
        },
        "ALL_GROUPS": lambda d: {
            "summary_title": "User Groups Overview",
            "total_count": d.get("groups", {}).get("totalCount", 0),
            "groups_summary": [
                {
                    "name": g.get("name"),
                    "member_count": g.get("memberCount", 0),
                    "id": g.get("id")
                }
                for g in d.get("groups", {}).get("nodes", [])[:10]
            ],
            "key_insight": f"Managing {d.get('groups', {}).get('totalCount', 0)} user groups",
            "drill_down_options": [
                "View groups with risk scores",
                "Find high-risk groups",
                "View group members"
            ],
            "suggested_actions": [
                "Review risk distribution across groups",
                "Target training by department/group",
                "Identify groups needing attention"
            ]
        },
        "ENROLLMENTS_PAST_DUE": lambda d: {
            "summary_title": "Past Due Training Enrollments",
            "total_count": len(d.get("enrollments", {}).get("nodes", [])),
            "sample_enrollments": [
                {
                    "user": f"{e.get('user', {}).get('firstName', '')} {e.get('user', {}).get('lastName', '')}".strip(),
                    "campaign": e.get("trainingCampaign", {}).get("name", "Unknown"),
                    "due_date": e.get("dueDate")
                }
                for e in d.get("enrollments", {}).get("nodes", [])[:5]
            ] if d.get("enrollments", {}).get("nodes") else [],
            "key_insight": f"{len(d.get('enrollments', {}).get('nodes', []))} enrollments are past their due date",
            "drill_down_options": [
                "View all past due enrollments",
                "Group by campaign",
                "View by user"
            ],
            "suggested_actions": [
                "Send reminder notifications",
                "Escalate to managers",
                "Review training schedule and deadlines"
            ]
        },
        "TENANT_INFO": lambda d: {
            "summary_title": "Account Overview",
            "account_name": d.get("account", {}).get("displayName", "N/A"),
            "key_metrics": {
                "risk_score": d.get("account", {}).get("latestRiskScore"),
                "total_users": d.get("account", {}).get("totalUsers"),
                "phish_prone": f"{d.get('account', {}).get('phishPronePercentage', 'N/A')}%"
            },
            "subscription_info": {
                "domain": d.get("account", {}).get("domain"),
                "subscription_level": d.get("account", {}).get("subscriptionLevel")
            },
            "key_insight": f"Account: {d.get('account', {}).get('displayName', 'N/A')} with {d.get('account', {}).get('totalUsers', 'N/A')} users",
            "drill_down_options": [
                "View security settings",
                "View risk score history",
                "View active campaigns"
            ],
            "suggested_actions": [
                "Review overall security posture",
                "Check active training campaigns",
                "Review high-risk users"
            ]
        }
    }

    formatter = summary_formatters.get(query_type)
    if formatter:
        try:
            summary = formatter(data)
            return {
                "formatted": True,
                "query_type": query_type,
                "summary": summary,
                "raw_data_available": True,
                "tip": "Request 'full data' or use drill-down options for more details"
            }
        except Exception as e:
            logger.warning(f"Smart summary formatting failed for {query_type}: {e}")
            # Fall through to default formatting

    # Default: return data as-is with minimal formatting
    return {
        "formatted": False,
        "query_type": query_type,
        "data": data,
        "tip": "No smart summary available for this query type - showing raw data"
    }


def format_result_for_question(user_question: str, query_name: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Format results based on question intent (Phase 3.2).

    Args:
        user_question: Original user question.
        query_name: Query that was executed.
        data: Raw result data.

    Returns:
        Formatted result optimized for the question type.
    """
    question_lower = user_question.lower()

    # COUNT questions → Simple number with context
    if any(word in question_lower for word in ["how many", "count", "number of", "total"]):
        return format_as_count(data, query_name, user_question)

    # LIST questions → Table format with key fields
    if any(word in question_lower for word in ["list", "show", "all", "who"]):
        return format_as_list(data, query_name, user_question)

    # COMPARISON questions → Side-by-side comparison
    if any(word in question_lower for word in ["compare", "vs", "versus", "difference", "between"]):
        return format_as_comparison(data, query_name)

    # STATUS questions → Status summary with key metrics
    if any(word in question_lower for word in ["status", "state", "progress", "how is"]):
        return format_as_status(data, query_name)

    # TREND questions → Historical data with direction
    if any(word in question_lower for word in ["trend", "over time", "history", "changing"]):
        return format_as_trend(data, query_name)

    # WHY/REASON questions → Explanation with context
    if any(word in question_lower for word in ["why", "reason", "cause", "explain"]):
        return format_as_explanation(data, query_name)

    # Default: Use smart summary
    return format_smart_summary(data, query_name)


def format_as_count(data: Dict[str, Any], query_name: str, user_question: str) -> Dict[str, Any]:
    """Format as a simple count with context."""
    count = 0
    item_type = "items"

    # Extract count based on query type
    if "users" in data:
        count = len(data.get("users", {}).get("nodes", []))
        item_type = "users"
    elif "trainingCampaigns" in data:
        count = data.get("trainingCampaigns", {}).get("totalCount", 0)
        item_type = "training campaigns"
    elif "groups" in data:
        count = data.get("groups", {}).get("totalCount", 0)
        item_type = "groups"
    elif "enrollments" in data:
        count = len(data.get("enrollments", {}).get("nodes", []))
        item_type = "enrollments"

    return {
        "format_type": "count",
        "count": count,
        "item_type": item_type,
        "answer": f"{count} {item_type}",
        "question": user_question,
        "details_available": True,
        "tip": "Ask 'show me the list' to see all items"
    }


def format_as_list(data: Dict[str, Any], query_name: str, user_question: str) -> Dict[str, Any]:
    """Format as a table/list with key fields."""
    items = []
    headers = []

    # Extract items and determine headers based on query type
    if "HIGH_RISK" in query_name:
        items = data.get("users", {}).get("nodes", [])
        headers = ["Name", "Risk Score", "Status"]
        formatted_items = [
            {
                "name": f"{u.get('firstName', '')} {u.get('lastName', '')}".strip(),
                "risk_score": u.get("currentRiskScore", "N/A"),
                "status": u.get("status", "N/A")
            }
            for u in items[:20]  # Limit to 20
        ]
    elif "TRAINING_CAMPAIGNS" in query_name:
        items = data.get("trainingCampaigns", {}).get("nodes", [])
        headers = ["Campaign Name", "Completion %", "Enrolled"]
        formatted_items = [
            {
                "name": c.get("name"),
                "completion": f"{c.get('percentComplete', 0)}%",
                "enrolled": c.get("totalUsers", 0)
            }
            for c in items[:20]
        ]
    else:
        # Generic formatting
        return format_smart_summary(data, query_name)

    return {
        "format_type": "list",
        "headers": headers,
        "items": formatted_items,
        "total_count": len(items),
        "showing": len(formatted_items),
        "question": user_question,
        "tip": f"Showing {len(formatted_items)} of {len(items)} items"
    }


def format_as_status(data: Dict[str, Any], query_name: str) -> Dict[str, Any]:
    """Format as status summary."""
    # Implementation based on query type
    if "ORGANIZATION_RISK" in query_name:
        risk_score = data.get("account", {}).get("latestRiskScore", "N/A")
        trend = data.get("account", {}).get("riskScoreTrend", "stable")

        status = "Good" if risk_score < 40 else "Needs Attention" if risk_score < 70 else "Critical"

        return {
            "format_type": "status",
            "status": status,
            "primary_metric": risk_score,
            "trend": trend,
            "summary": f"Organization security status: {status} (Risk Score: {risk_score}, Trend: {trend})",
            "recommendation": "Review high-risk users and run additional training" if status != "Good" else "Maintain current security posture"
        }

    return format_smart_summary(data, query_name)


def format_as_comparison(data: Dict[str, Any], query_name: str) -> Dict[str, Any]:
    """Format as side-by-side comparison (placeholder)."""
    # Basic implementation - can be expanded in the future
    return {
        "format_type": "comparison",
        "message": "Comparison formatting not yet implemented for this query type",
        **format_smart_summary(data, query_name)
    }


def format_as_trend(data: Dict[str, Any], query_name: str) -> Dict[str, Any]:
    """Format as trend/historical data (placeholder)."""
    # Basic implementation - can be expanded in the future
    return {
        "format_type": "trend",
        "message": "Trend formatting not yet implemented for this query type",
        **format_smart_summary(data, query_name)
    }


def format_as_explanation(data: Dict[str, Any], query_name: str) -> Dict[str, Any]:
    """Format as explanation with context (placeholder)."""
    # Basic implementation - can be expanded in the future
    return {
        "format_type": "explanation",
        "message": "Explanation formatting not yet implemented for this query type",
        **format_smart_summary(data, query_name)
    }
