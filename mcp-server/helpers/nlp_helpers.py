"""Natural language processing helpers for variable extraction.

Week 3 Refactoring:
- Extracted from main.py lines 1469-1588
- Provides NLP-based extraction of variables from user questions (Phase 4.1)
- Searches for campaigns and users by name

Improved Architecture (2025-10-14):
- Refactored to accept conversation_context and graphql_tools as parameters
- Eliminates fragile sys.modules pattern
- More testable and maintainable
"""

import logging
from typing import Dict, Any, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from helpers.conversation_context import ConversationContext
    from graphql_tools import GraphQLTools

logger = logging.getLogger(__name__)


async def search_campaigns_by_name(
    campaign_name: str,
    conversation_context: Optional["ConversationContext"] = None,
    graphql_tools: Optional["GraphQLTools"] = None
) -> List[Dict[str, Any]]:
    """Search for campaigns by name (Phase 4.1 helper).

    Args:
        campaign_name: Name or partial name to search for.
        conversation_context: ConversationContext instance for accessing cached campaigns.
        graphql_tools: GraphQLTools instance for executing queries.

    Returns:
        List of matching campaigns with id and name fields.
    """
    # Import here to avoid circular dependency
    from query_library import QueryLibrary

    try:
        # Use available_campaigns from context if available
        if conversation_context and "available_campaigns" in conversation_context.context:
            for name, cid in conversation_context.context["available_campaigns"].items():
                if campaign_name.lower() in name.lower():
                    return [{"id": cid, "name": name}]

        # Otherwise, execute a query to search
        query = QueryLibrary.get_query("ACTIVE_TRAINING_CAMPAIGNS")
        if query and graphql_tools:
            result = await graphql_tools.execute_query(query, None)
            campaigns = result.get("trainingCampaigns", {}).get("nodes", [])
            matching = [c for c in campaigns if campaign_name.lower() in c.get("name", "").lower()]
            return matching[:5]  # Return top 5 matches
    except Exception as e:
        logger.warning(f"Campaign search failed: {e}")

    return []


async def search_users_by_name(
    user_name: str,
    conversation_context: Optional["ConversationContext"] = None,
    graphql_tools: Optional["GraphQLTools"] = None
) -> List[Dict[str, Any]]:
    """Search for users by name (Phase 4.1 helper).

    Args:
        user_name: Name or partial name to search for.
        conversation_context: ConversationContext instance for accessing cached users.
        graphql_tools: GraphQLTools instance for executing queries.

    Returns:
        List of matching users with id and name fields.
    """
    # Import here to avoid circular dependency
    from query_library import QueryLibrary

    try:
        # Use available_users from context if available
        if conversation_context and "available_users" in conversation_context.context:
            for name, uid in conversation_context.context["available_users"].items():
                if user_name.lower() in name.lower():
                    return [{"id": uid, "name": name}]

        # Otherwise, execute FIND_USER_TEMPLATE with searchTerm
        query = QueryLibrary.get_query("FIND_USER_TEMPLATE")
        if query and graphql_tools:
            result = await graphql_tools.execute_query(query, {"searchTerm": user_name})
            users = result.get("users", {}).get("nodes", [])
            return users[:5]  # Return top 5 matches
    except Exception as e:
        logger.warning(f"User search failed: {e}")

    return []


async def extract_variables_from_question(
    user_question: str,
    variables_needed: List[str],
    conversation_context: Optional["ConversationContext"] = None,
    graphql_tools: Optional["GraphQLTools"] = None
) -> Dict[str, Any]:
    """Extract variable values from natural language question (Phase 4.1).

    Args:
        user_question: The natural language question from the user.
        variables_needed: List of variable names to extract (e.g., ['campaignId', 'userId']).
        conversation_context: ConversationContext instance for accessing cached data.
        graphql_tools: GraphQLTools instance for executing queries.

    Returns:
        Dictionary with extracted variable values and metadata.

    Examples:
        "Who hasn't completed NXTThingRPO Managers training?"
        → Extract campaign name, search for matching campaign

        "Show me John Smith's training status"
        → Extract user name, search for user
    """
    import re

    extracted = {}

    for var in variables_needed:
        if var == "campaignId":
            # Look for campaign name in question
            # Pattern: quoted text, proper nouns, or text before "training/campaign"
            campaign_patterns = [
                r'"([^"]+)"',  # Quoted text
                r'\'([^\']+)\'',  # Single quoted
                r'([A-Z][A-Za-z0-9\s]+?)(?:\s+training|\s+campaign)',  # Proper noun before training/campaign
            ]

            for pattern in campaign_patterns:
                match = re.search(pattern, user_question)
                if match:
                    campaign_name = match.group(1).strip()
                    logger.info(f"Extracted campaign name from question: {campaign_name}")
                    # Search for campaign by name (pass context and tools)
                    campaigns = await search_campaigns_by_name(campaign_name, conversation_context, graphql_tools)
                    if campaigns:
                        extracted["campaignId"] = campaigns[0].get("id")
                        extracted["_campaign_name_used"] = campaign_name
                        extracted["_campaign_match_confidence"] = "high" if len(campaigns) == 1 else "medium"
                        logger.info(f"Found campaign ID: {extracted['campaignId']}")
                        break

        elif var == "searchTerm":
            # Extract person names using proper noun patterns
            name_patterns = [
                r'\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b',  # First Last
                r'\b([A-Z][a-z]+\s+[A-Z]\.\s+[A-Z][a-z]+)\b',  # First M. Last
            ]

            for pattern in name_patterns:
                match = re.search(pattern, user_question)
                if match:
                    name = match.group(1).strip()
                    extracted["searchTerm"] = name
                    extracted["_search_term_used"] = name
                    logger.info(f"Extracted search term from question: {name}")
                    break

        elif var == "userId":
            # Extract person names using proper noun patterns
            name_patterns = [
                r'\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b',  # First Last
                r'\b([A-Z][a-z]+\s+[A-Z]\.\s+[A-Z][a-z]+)\b',  # First M. Last
            ]

            for pattern in name_patterns:
                match = re.search(pattern, user_question)
                if match:
                    name = match.group(1).strip()
                    logger.info(f"Extracted user name from question: {name}")
                    # Search for user by name (pass context and tools)
                    users = await search_users_by_name(name, conversation_context, graphql_tools)
                    if users:
                        extracted["userId"] = users[0].get("id")
                        extracted["_user_name_used"] = name
                        extracted["_user_match_confidence"] = "high" if len(users) == 1 else "medium"
                        logger.info(f"Found user ID: {extracted['userId']}")
                        break

    return extracted
