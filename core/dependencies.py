"""
Core dependencies for FastAPI routes.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from config import get_db, get_settings
from typing import Annotated


settings = get_settings()
security = HTTPBearer()


# Database dependency
DatabaseDep = Annotated[object, Depends(get_db)]


# Auth dependency (will implement later)
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """Verify JWT token and return user."""
    # TODO: Implement JWT verification
    # For now, just extract token
    token = credentials.credentials
    return {"token": token}


CurrentUser = Annotated[dict, Depends(get_current_user)]
