"""
Analytics models for MongoDB.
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


class MetricEvent(BaseModel):
    """Single metric event."""
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    endpoint: str
    method: str  # GET, POST, etc.
    status_code: int
    latency_ms: int
    user_id: Optional[PyObjectId] = None
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class AggregatedMetrics(BaseModel):
    """Aggregated metrics for a time period."""
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    period_start: datetime
    period_end: datetime
    endpoint: Optional[str] = None  # None = all endpoints
    
    # Request metrics
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    
    # Latency metrics (ms)
    avg_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    
    # Error rate
    error_rate: float = 0.0
    
    # User metrics
    unique_users: int = 0
    requests_per_user: float = 0.0
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
