"""
Suggestion API schemas - Request/response models.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class SuggestionType(str, Enum):
    """Types of suggestions."""
    COMPLETION = "completion"
    CORRECTION = "correction"
    REWRITE = "rewrite"


class SuggestionSource(str, Enum):
    """Source of suggestion."""
    NGRAM = "ngram"
    LLM = "llm"
    HYBRID = "hybrid"


class SuggestionRequest(BaseModel):
    """Request for suggestion."""
    user_id: str = Field(..., description="User ID")
    text_before_cursor: str = Field(..., description="Text before cursor")
    text_after_cursor: Optional[str] = Field(None, description="Text after cursor")
    app_name: Optional[str] = Field(None, description="Current application")
    document_type: Optional[str] = Field(None, description="Document type")
    max_suggestions: int = Field(default=3, ge=1, le=10, description="Max suggestions to return")


class HybridSuggestionRequest(BaseModel):
    """Request for hybrid (N-gram + LLM) suggestion."""
    user_id: str = Field(..., description="User ID")
    session_id: str = Field(..., description="Session ID")
    text_before_cursor: str = Field(..., description="Text before cursor")
    text_after_cursor: Optional[str] = Field(None, description="Text after cursor")
    app_context: Optional[dict] = Field(None, description="Current app context")
    max_ngram_suggestions: int = Field(default=3, ge=1, le=5)
    include_llm: bool = Field(default=True, description="Include LLM completion")


class Suggestion(BaseModel):
    """Single suggestion."""
    text: str = Field(..., description="Suggestion text")
    type: SuggestionType = Field(..., description="Suggestion type")
    source: SuggestionSource = Field(..., description="Suggestion source")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    metadata: Optional[dict] = Field(default_factory=dict, description="Additional metadata")


class SuggestionResponse(BaseModel):
    """Response with suggestions."""
    suggestions: List[Suggestion] = Field(..., description="List of suggestions")
    latency_ms: int = Field(..., description="Processing latency in milliseconds")
    session_id: str = Field(..., description="Session ID")


class HybridSuggestionResponse(BaseModel):
    """Response for hybrid suggestion."""
    ngram_words: List[str] = Field(default_factory=list, description="N-gram word completions")
    llm_completion: Optional[str] = Field(None, description="LLM sentence completion")
    llm_confidence: Optional[float] = Field(None, description="LLM confidence score")
    combined_suggestions: List[Suggestion] = Field(default_factory=list, description="Combined suggestions")
    latency_breakdown: dict = Field(default_factory=dict, description="Latency per component")
    total_latency_ms: int = Field(..., description="Total processing time")
