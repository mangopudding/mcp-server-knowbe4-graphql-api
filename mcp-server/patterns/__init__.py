"""Pattern matching for query suggestion."""

from .pattern_definitions import (
    TRAINING_PATTERNS,
    USER_PATTERNS,
    PHISHING_PATTERNS,
    SECURITY_PATTERNS,
    ACCOUNT_PATTERNS,
    GROUP_PATTERNS,
    AUDIT_PATTERNS,
    ENROLLMENT_PATTERNS,
    TOPIC_KEYWORDS
)
from .pattern_matcher import PatternMatcher

__all__ = [
    "TRAINING_PATTERNS",
    "USER_PATTERNS",
    "PHISHING_PATTERNS",
    "SECURITY_PATTERNS",
    "ACCOUNT_PATTERNS",
    "GROUP_PATTERNS",
    "AUDIT_PATTERNS",
    "ENROLLMENT_PATTERNS",
    "TOPIC_KEYWORDS",
    "PatternMatcher"
]
