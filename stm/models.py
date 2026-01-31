"""
STM data models (in-memory structures).
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class MoodState(str, Enum):
    """User mood states."""
    FOCUSED = "focused"
    STRESSED = "stressed"
    CASUAL = "casual"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    FRUSTRATED = "frustrated"


class TextWindow(BaseModel):
    """Recent text context."""
    before_cursor: str = Field(default="", max_length=2000)
    after_cursor: str = Field(default="", max_length=500)
    selected_text: Optional[str] = Field(default=None, max_length=1000)
    cursor_position: int = 0


class CurrentContext(BaseModel):
    """Current application context."""
    app_name: str = Field(default="", max_length=100)
    app_title: str = Field(default="", max_length=200)
    document_type: Optional[str] = None  # email, document, code, chat, etc.
    file_path: Optional[str] = None
    url: Optional[str] = None


class ClipboardEntry(BaseModel):
    """Clipboard history entry."""
    content: str = Field(..., max_length=5000)
    copied_at: datetime
    source_app: Optional[str] = None
    relevance_score: float = 0.0  # 0-1, calculated by clipboard intelligence


class CrossAppContext(BaseModel):
    """Cross-application context tracking."""
    recent_apps: List[str] = Field(default_factory=list, max_items=10)
    clipboard_history: List[ClipboardEntry] = Field(default_factory=list, max_items=5)
    inferred_workflow: Optional[str] = None  # e.g., "report_writing_from_research"
    last_app_switch_at: Optional[datetime] = None


class BehavioralSignals(BaseModel):
    """User behavioral signals."""
    typing_speed_wpm: float = 0.0
    backspace_ratio: float = 0.0  # Backspaces / total keystrokes
    pause_duration_ms: int = 0
    rejection_count: int = 0  # Recent suggestion rejections
    acceptance_count: int = 0


class MoodEstimation(BaseModel):
    """Estimated user mood."""
    current_mood: MoodState = MoodState.CASUAL
    confidence: float = 0.5  # 0-1
    factors: Dict[str, float] = Field(default_factory=dict)  # Factor scores
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class TemporalContext(BaseModel):
    """Time-based context."""
    session_start: datetime = Field(default_factory=datetime.utcnow)
    last_activity: datetime = Field(default_factory=datetime.utcnow)
    active_duration_seconds: int = 0


class SessionSTM(BaseModel):
    """Complete STM structure for a session."""
    user_id: str
    device_id: str
    
    # Context
    text_window: TextWindow = Field(default_factory=TextWindow)
    current_context: CurrentContext = Field(default_factory=CurrentContext)
    cross_app_context: CrossAppContext = Field(default_factory=CrossAppContext)
    
    # Behavioral
    behavioral_signals: BehavioralSignals = Field(default_factory=BehavioralSignals)
    mood_estimation: MoodEstimation = Field(default_factory=MoodEstimation)
    
    # Temporal
    temporal_context: TemporalContext = Field(default_factory=TemporalContext)
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
