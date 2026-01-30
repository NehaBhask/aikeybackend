"""
Pydantic schemas for feedback API.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime


class LogFeedbackRequest(BaseModel):
    """Request to log feedback."""
    device_id: str
    suggestion_id: str = Field(..., description="Unique suggestion identifier")
    action: str = Field(..., pattern="^(accepted|rejected|ignored|edited)$")
    suggestion_text: str = Field(..., max_length=500)
    suggestion_source: str = Field(..., pattern="^(ngram|llm|hybrid)$")
    context_before: str = Field(default="", max_length=1000)
    context_after: Optional[str] = Field(default="", max_length=500)
    user_edit: Optional[str] = Field(default=None, max_length=500)
    latency_ms: int = Field(ge=0)
    metadata: Optional[Dict[str, Any]] = None


class FeedbackResponse(BaseModel):
    """Response after logging feedback."""
    message: str
    feedback_id: str


class FeedbackStatsResponse(BaseModel):
    """User feedback statistics."""
    total_suggestions: int
    accepted_count: int
    rejected_count: int
    ignored_count: int
    edited_count: int
    acceptance_rate: float
    source_preference: Dict[str, int]
    avg_latency_ms: float
    last_updated: datetime


class PatternInsightResponse(BaseModel):
    """Extracted pattern insights."""
    common_rejections: list[str]  # Frequently rejected patterns
    common_acceptances: list[str]  # Frequently accepted patterns
    preferred_source: str  # ngram, llm, or hybrid
    peak_performance_hours: list[int]  # Hours with best acceptance
    insights_count: int
