"""Formatting utilities for query results and error messages.

Week 3 Refactoring:
- Extracts ~450 lines of formatting logic from main.py
- Provides clean API for result formatting and error enhancement
"""

from .error_formatter import enhance_error_message
from .result_formatter import (
    format_smart_summary,
    format_result_for_question,
    format_as_count,
    format_as_list,
    format_as_status,
    format_as_comparison,
    format_as_trend,
    format_as_explanation
)

__all__ = [
    "enhance_error_message",
    "format_smart_summary",
    "format_result_for_question",
    "format_as_count",
    "format_as_list",
    "format_as_status",
    "format_as_comparison",
    "format_as_trend",
    "format_as_explanation"
]
