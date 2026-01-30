"""
Feedback models for MongoDB.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic."""
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")


class FeedbackEvent(BaseModel):
    """Feedback event document."""
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    device_id: str
    suggestion_id: str
    action: str  # accepted, rejected, ignored, edited
    suggestion_text: str
    suggestion_source: str  # ngram, llm, hybrid
    context_before: str
    context_after: Optional[str] = ""
    user_edit: Optional[str] = None  # If edited, what user typed instead
    latency_ms: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = {}
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class UserFeedbackStats(BaseModel):
    """Aggregated feedback statistics per user."""
    
    user_id: PyObjectId
    total_suggestions: int = 0
    accepted_count: int = 0
    rejected_count: int = 0
    ignored_count: int = 0
    edited_count: int = 0
    
    # Source preference
    ngram_accepted: int = 0
    llm_accepted: int = 0
    hybrid_accepted: int = 0
    
    # Average latency
    avg_latency_ms: float = 0.0
    
    # Acceptance rate (0.0-1.0)
    acceptance_rate: float = 0.0
    
    # Last updated
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
