"""
Pydantic schemas for STM API.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

from .models import (
    TextWindow,
    CurrentContext,
    CrossAppContext,
    BehavioralSignals,
    MoodEstimation,
    SessionSTM
)


class STMUpdateRequest(BaseModel):
    """Request to update STM."""
    device_id: str = Field(..., max_length=100)
    
    # Optional fields to update
    text_window: Optional[TextWindow] = None
    current_context: Optional[CurrentContext] = None
    cross_app_context: Optional[CrossAppContext] = None
    behavioral_signals: Optional[BehavioralSignals] = None
    mood_estimation: Optional[MoodEstimation] = None
    
    # Partial updates allowed
    partial: bool = True  # If True, merge with existing; if False, replace


class STMGetRequest(BaseModel):
    """Request to get STM."""
    device_id: Optional[str] = None  # If None, return all devices


class STMClearRequest(BaseModel):
    """Request to clear STM."""
    device_id: Optional[str] = None  # If None, clear all devices


class STMResponse(BaseModel):
    """STM data response."""
    stm: SessionSTM
    size_bytes: int
    encrypted: bool = True


class STMStatusResponse(BaseModel):
    """STM status response."""
    user_id: str
    devices: Dict[str, Dict[str, Any]]  # {device_id: {size, last_updated}}
    total_size_bytes: int
    max_size_bytes: int
