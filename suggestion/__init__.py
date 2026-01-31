"""
Suggestion module - Core orchestrator for hybrid suggestions.
Combines N-gram + LLM suggestions with quality filtering.
"""
from suggestion.router import router as suggestion_router
from suggestion.engine import SuggestionEngine
from suggestion.quality_filter import QualityFilter
from suggestion.threshold import ThresholdCalculator

__all__ = [
    "suggestion_router",
    "SuggestionEngine",
    "QualityFilter",
    "ThresholdCalculator",
]
