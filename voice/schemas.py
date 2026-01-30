"""
Pydantic schemas for voice API.
"""
from pydantic import BaseModel, Field
from typing import Optional


class TranscriptionResponse(BaseModel):
    """Voice transcription response."""
    text: str
    language: str
    duration_seconds: float = Field(ge=0.0)
    confidence: float = Field(ge=0.0, le=1.0)
    processing_time_ms: int
    from_cache: bool = False


class LanguageDetectionResponse(BaseModel):
    """Language detection response."""
    language: str
    confidence: float = Field(ge=0.0, le=1.0)


class VoiceStatsResponse(BaseModel):
    """Voice service statistics."""
    cache_stats: dict
    supported_formats: list[str]
    max_file_size_mb: float
