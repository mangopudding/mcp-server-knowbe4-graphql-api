"""Topic-based query discovery system."""

from .topic_definitions import TOPIC_MAP
from .topic_resolver import TopicResolver

__all__ = ["TOPIC_MAP", "TopicResolver"]
