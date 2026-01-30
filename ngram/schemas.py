"""
Pydantic schemas for N-gram API.
"""
from pydantic import BaseModel, Field
from typing import List, Optional


class NGramSuggestion(BaseModel):
    """N-gram suggestion."""
    text: str
    confidence: float = Field(ge=0.0, le=1.0)


class NGramResponse(BaseModel):
    """N-gram suggestion response."""
    suggestions: List[NGramSuggestion]
    latency_ms: int
    source: str = "ngram"


class HybridSuggestion(BaseModel):
    """Hybrid suggestion with source."""
    text: str
    confidence: float
    source: str  # "ngram" or "llm"


class HybridResponse(BaseModel):
    """Hybrid suggestion response merging N-gram + LLM."""
    suggestions: List[HybridSuggestion]
    ngram_latency_ms: Optional[int] = None
    llm_latency_ms: Optional[int] = None
    total_latency_ms: int
    first_responder: Optional[str] = None
    sources_used: List[str]


class TrainRequest(BaseModel):
    """Request to train N-gram model."""
    text: str = Field(..., min_length=10, max_length=50000)


class NGramStatsResponse(BaseModel):
    """N-gram model statistics."""
    n: int
    total_ngrams: int
    unique_contexts: int
    vocab_size: int
    model_path: str
    latency_target_ms: int
