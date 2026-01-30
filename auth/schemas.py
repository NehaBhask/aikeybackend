"""
Pydantic schemas for authentication API.
"""
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime
import re


class RegisterRequest(BaseModel):
    """User registration request."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: str = Field(..., min_length=1, max_length=100)
    device_name: str = Field(..., max_length=50)
    device_platform: str = Field(..., pattern="^(web|desktop|mobile)$")
    accept_terms: bool
    accept_privacy: bool
    
    @validator("password")
    def validate_password(cls, v):
        """Validate password strength."""
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[0-9]", v):
            raise ValueError("Password must contain at least one number")
        return v
    
    @validator("accept_terms", "accept_privacy")
    def validate_acceptance(cls, v):
        """Ensure terms and privacy are accepted."""
        if not v:
            raise ValueError("Must accept terms and privacy policy")
        return v


class LoginRequest(BaseModel):
    """Login request."""
    email: EmailStr
    password: str
    device_name: str = Field(..., max_length=50)
    device_platform: str = Field(..., pattern="^(web|desktop|mobile)$")
    device_id: Optional[str] = None  # For device identification


class LogoutRequest(BaseModel):
    """Logout request."""
    device_id: Optional[str] = None  # If None, logout current session
    all_devices: bool = False  # If True, logout from all devices


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""
    refresh_token: str


class AuthResponse(BaseModel):
    """Authentication response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: "UserResponse"


class UserResponse(BaseModel):
    """User response data."""
    id: str
    email: str
    full_name: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime]


class SessionResponse(BaseModel):
    """Session response."""
    session_id: str
    device_name: str
    device_platform: str
    created_at: datetime
    last_accessed_at: datetime
    is_current: bool = False
