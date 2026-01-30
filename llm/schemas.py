"""
Pydantic schemas for LLM/Suggestion API.
"""
from pydantic import BaseModel, Field
from typing import Optional, List


class SuggestionRequest(BaseModel):
    """Request for text suggestions."""
    text_before: str = Field(..., max_length=5000, description="Text before cursor")
    text_after: Optional[str] = Field(default="", max_length=1000, description="Text after cursor")
    max_suggestions: int = Field(default=3, ge=1, le=5, description="Number of suggestions")
    use_stm: bool = Field(default=True, description="Use STM context")
    device_id: Optional[str] = None


class Suggestion(BaseModel):
    """Single suggestion."""
    text: str
    confidence: float = Field(ge=0.0, le=1.0, default=0.8)


class SuggestionResponse(BaseModel):
    """Response with suggestions."""
    suggestions: List[Suggestion]
    source: str  # "openrouter", "ollama", "ngram"
    latency_ms: int


class CompletionRequest(BaseModel):
    """General text completion request."""
    prompt: str = Field(..., max_length=10000)
    max_tokens: int = Field(default=100, ge=1, le=500)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    stream: bool = Field(default=True)


class LLMHealthResponse(BaseModel):
    """LLM provider health status."""
    openrouter: dict
    ollama: dict
