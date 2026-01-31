"""
Feedback models for MongoDB.
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime
from bson import ObjectId


class PyObjectId(str):
    """Custom ObjectId type for Pydantic v2."""
    
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler):
        from pydantic_core import core_schema
        
        return core_schema.union_schema([
            core_schema.is_instance_schema(ObjectId),
            core_schema.chain_schema([
                core_schema.str_schema(),
                core_schema.no_info_plain_validator_function(cls.validate),
            ])
        ],
        serialization=core_schema.plain_serializer_function_ser_schema(str)
        )
    
    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return str(v)
        if isinstance(v, str):
            if not ObjectId.is_valid(v):
                raise ValueError("Invalid ObjectId")
            return v
        raise ValueError("Invalid ObjectId")


class FeedbackEvent(BaseModel):
    """Feedback event document."""
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )
    
    id: Optional[PyObjectId] = Field(default_factory=lambda: str(ObjectId()), alias="_id")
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


class UserFeedbackStats(BaseModel):
    """Aggregated feedback statistics per user."""
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )
    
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
