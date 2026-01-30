"""
Pydantic schemas for analytics API.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict


class EndpointStatsResponse(BaseModel):
    """Endpoint statistics."""
    total_requests: int
    avg_latency_ms: float
    p95_latency_ms: float
    error_rate: float
    requests_per_hour: float


class TopEndpointResponse(BaseModel):
    """Top endpoint data."""
    endpoint: str
    count: int
    avg_latency_ms: float


class UserActivityResponse(BaseModel):
    """User activity statistics."""
    total_requests: int
    endpoints_used: List[str]
    avg_latency_ms: float


class HourlyBreakdownResponse(BaseModel):
    """Hourly request breakdown."""
    hour: str
    count: int


class SystemOverviewResponse(BaseModel):
    """System-wide overview."""
    total_requests_24h: int
    avg_latency_ms: float
    error_rate: float
    unique_users_24h: int
    top_endpoints: List[TopEndpointResponse]


class MetricEventResponse(BaseModel):
    """Single metric event."""
    timestamp: str
    endpoint: str
    method: str
    status_code: int
    latency_ms: int
    user_id: Optional[str] = None
