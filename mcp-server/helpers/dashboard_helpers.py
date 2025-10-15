"""Dashboard detection and follow-up suggestion utilities.

Week 3 Refactoring:
- Extracted from main.py lines 1595-1951
- Provides follow-up suggestions (Phase 4.3)
- Detects and executes dashboard/overview queries with composite results
"""

import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


FOLLOW_UP_SUGGESTIONS = {
    "HIGH_RISK_USERS": [
        {
            "query": "USER_ENROLLMENTS_TEMPLATE",
            "prompt": "View training completion for high-risk users?",
            "context_needed": ["userId"]
        },
        {
            "query": "RECENT_PHISHING_RUNS",
            "prompt": "Check recent phishing test results?",
            "context_needed": []
        }
    ],
    "ACTIVE_TRAINING_CAMPAIGNS": [
        {
            "query": "INCOMPLETE_ENROLLMENTS_TEMPLATE",
            "prompt": "See who hasn't completed training?",
            "context_needed": ["campaignId"]
        },
        {
            "query": "ENROLLMENTS_PAST_DUE",
            "prompt": "View past due enrollments?",
            "context_needed": []
        }
    ],
    "ORGANIZATION_RISK_SCORE": [
        {
            "query": "HIGH_RISK_USERS",
            "prompt": "View your highest-risk users?",
            "context_needed": []
        },
        {
            "query": "ACTIVE_TRAINING_CAMPAIGNS",
            "prompt": "Check active training campaigns?",
            "context_needed": []
        }
    ],
    "FIND_USER_TEMPLATE": [
        {
            "query": "USER_ENROLLMENTS_TEMPLATE",
            "prompt": "View this user's training enrollments?",
            "context_needed": ["userId"]
        },
        {
            "query": "USER_DETAILS_TEMPLATE",
            "prompt": "Get detailed user information?",
            "context_needed": ["userId"]
        }
    ],
    "TENANT_INFO": [
        {
            "query": "ORGANIZATION_RISK_SCORE",
            "prompt": "Check your organization's risk score?",
            "context_needed": []
        },
        {
            "query": "ACTIVE_TRAINING_CAMPAIGNS",
            "prompt": "View active training campaigns?",
            "context_needed": []
        }
    ]
}


def generate_follow_up_suggestions(query_name: str, has_context: Dict[str, bool]) -> List[Dict[str, Any]]:
    """Generate contextual follow-up suggestions (Phase 4.3)."""
    suggestions = FOLLOW_UP_SUGGESTIONS.get(query_name, [])

    available_suggestions = []
    for suggestion in suggestions:
        # Check if we have context for required variables
        needs_context = suggestion["context_needed"]
        can_execute = all(has_context.get(var, False) for var in needs_context)

        available_suggestions.append({
            "query": suggestion["query"],
            "prompt": suggestion["prompt"],
            "can_execute_now": can_execute,
            "needs": needs_context if not can_execute else []
        })

    return available_suggestions


async def detect_and_execute_dashboard(user_question: str) -> Optional[Dict[str, Any]]:
    """Detect dashboard/overview questions and auto-execute composite queries.

    Args:
        user_question: User's natural language question.

    Returns:
        Dashboard results with combined data, or None if not a dashboard question.
    """
    import re
    import asyncio
    import time

    # Import here to avoid circular dependency
    import sys
    main_module = sys.modules.get('__main__')
    if not main_module:
        logger.warning("Cannot access main module for get_quick_query")
        return None

    get_quick_query = getattr(main_module, 'get_quick_query', None)
    if not get_quick_query:
        logger.warning("get_quick_query not found in main module")
        return None

    # Import format_smart_summary from formatters
    from formatters import format_smart_summary

    question_lower = user_question.lower()

    dashboard_patterns = {
        "security_dashboard": {
            "pattern": r"(security|risk).*(dashboard|overview|summary|report)",
            "queries": ["ORGANIZATION_RISK_SCORE", "HIGH_RISK_USERS", "ACTIVE_PHISHING_CAMPAIGNS"],
            "description": "Complete security overview"
        },
        "training_dashboard": {
            "pattern": r"(training).*(dashboard|overview|summary|report)",
            "queries": ["ACTIVE_TRAINING_CAMPAIGNS", "TRAINING_COMPLETION_STATUS", "ENROLLMENTS_PAST_DUE"],
            "description": "Complete training overview"
        },
        "executive_dashboard": {
            "pattern": r"(executive|complete|full|overall).*(dashboard|overview|report)",
            "queries": ["TENANT_INFO", "ORGANIZATION_RISK_SCORE", "ACTIVE_TRAINING_CAMPAIGNS", "HIGH_RISK_USERS"],
            "description": "Executive-level overview"
        },
        "account_overview": {
            "pattern": r"(account|tenant).*(overview|summary|dashboard)",
            "queries": ["TENANT_INFO", "SECURITY_SETTINGS", "ACTIVE_USER_COUNT"],
            "description": "Account overview"
        },
        "phishing_dashboard": {
            "pattern": r"(phish|phishing).*(dashboard|overview|summary|report)",
            "queries": ["ACTIVE_PHISHING_CAMPAIGNS", "RECENT_PHISHING_RUNS", "CAMPAIGN_PERFORMANCE_COMPARISON"],
            "description": "Phishing campaign overview"
        }
    }

    # Try to match dashboard patterns
    for dashboard_type, config in dashboard_patterns.items():
        pattern: str = config["pattern"]  # type: ignore
        if re.search(pattern, question_lower):
            logger.info(f"Detected dashboard query: {dashboard_type}")

            start_time = time.time()

            # Execute all queries in parallel
            tasks = []
            for query_name in config["queries"]:
                task = get_quick_query(query_name=query_name, use_cache=True, user_question=user_question)
                tasks.append(task)

            # Wait for all queries to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)

            duration_ms = (time.time() - start_time) * 1000

            # Combine results
            dashboard_data = {}
            successful_queries = []
            failed_queries = []

            for query_name, result in zip(config["queries"], results):
                if isinstance(result, Exception):
                    logger.warning(f"Dashboard query {query_name} failed: {result}")
                    failed_queries.append({"query": query_name, "error": str(result)})
                elif isinstance(result, dict) and result.get("success"):
                    dashboard_data[query_name] = result["data"]
                    successful_queries.append(query_name)
                elif isinstance(result, dict):
                    logger.warning(f"Dashboard query {query_name} returned error")
                    failed_queries.append({"query": query_name, "error": result.get("error", "Unknown error")})
                else:
                    logger.warning(f"Dashboard query {query_name} returned unexpected type: {type(result)}")
                    failed_queries.append({"query": query_name, "error": "Unexpected result type"})

            # Format each section with smart summaries
            formatted_sections = {}
            for query_name, data in dashboard_data.items():
                formatted_sections[query_name] = format_smart_summary(data, query_name)

            logger.info(f"Dashboard query completed: {len(successful_queries)}/{len(config['queries'])} successful in {duration_ms:.0f}ms")

            return {
                "success": True,
                "answer_type": "dashboard",
                "dashboard_type": dashboard_type,
                "description": config["description"],
                "user_question": user_question,
                "queries_executed": config["queries"],
                "successful_queries": successful_queries,
                "failed_queries": failed_queries if failed_queries else None,
                "sections": formatted_sections,
                "execution_time_ms": duration_ms,
                "message": f"Generated {config['description']} with {len(successful_queries)} sections",
                "tip": "Each section can be drilled down for more details"
            }

    # No dashboard pattern matched
    return None
