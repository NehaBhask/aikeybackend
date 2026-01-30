"""
Pydantic schemas for intelligence API.
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any


class MoodResponse(BaseModel):
    """Mood estimation response."""
    current_mood: str
    confidence: float = Field(ge=0.0, le=1.0)
    factors: Dict[str, float]


class ClipboardItem(BaseModel):
    """Clipboard item with relevance."""
    content: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    source_app: Optional[str] = None


class WorkflowResponse(BaseModel):
    """Workflow detection response."""
    type: str
    confidence: float = Field(ge=0.0, le=1.0)
    context_hints: Dict[str, Any]


class IntelligenceAnalysisResponse(BaseModel):
    """Complete intelligence analysis."""
    mood: Optional[MoodResponse] = None
    clipboard_relevance: List[ClipboardItem] = []
    workflow: Optional[WorkflowResponse] = None
    analysis_time_ms: int


class AnalyzeContextRequest(BaseModel):
    """Request for context analysis."""
    device_id: str
    current_text: Optional[str] = Field(default="", max_length=5000)
