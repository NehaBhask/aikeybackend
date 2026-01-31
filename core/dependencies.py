"""
FastAPI Dependencies - Reusable Dependency Injection.

This module defines FastAPI dependencies for route handlers.
Dependencies are functions that run before route handlers to:
    - Extract and validate request data
    - Enforce authentication/authorization
    - Provide database connections
    - Inject services (LLM, STM, etc.)

Why Dependency Injection:
    - Reusability: Write auth logic once, use in all protected routes
    - Testability: Mock dependencies in tests
    - Separation of concerns: Auth logic separate from business logic
    - Type safety: Dependencies are typed, enabling IDE autocomplete

Usage Example:
    @router.get("/protected")
    async def protected_route(
        user: CurrentUser,  # Auto-injected, JWT verified
        db: DatabaseDep      # Auto-injected, database connection
    ):
        return {"user_id": user["user_id"]}

FastAPI Dependency System:
    1. Route declares dependency via type annotation
    2. FastAPI calls dependency function before route handler
    3. Dependency result is injected into route handler
    4. If dependency raises HTTPException, route handler never runs

Design Decisions:
    - Annotated types for DRY: CurrentUser instead of Depends(get_current_user)
    - Placeholder auth: JWT verification not yet implemented
    - Database optional: Some routes work without DB (in-memory STM)
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from config import get_db, get_settings
from typing import Annotated


settings = get_settings()

# ===== SECURITY SCHEME =====
# HTTPBearer: Extracts "Authorization: Bearer <token>" header
# This doesn't validate the token, just extracts it
# Validation happens in get_current_user()
security = HTTPBearer()


# ===== DATABASE DEPENDENCY =====
# Provides async MongoDB database connection to routes
# Usage: async def my_route(db: DatabaseDep):
#
# Annotated type alias for cleaner code:
#     Instead of: db = Depends(get_db)
#     We write: db: DatabaseDep
DatabaseDep = Annotated[object, Depends(get_db)]


# ===== AUTHENTICATION DEPENDENCY =====
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Verify JWT token and return authenticated user.
    
    This dependency extracts the Bearer token from the Authorization header,
    validates it, and returns the user information.
    
    Flow:
        1. HTTPBearer extracts token from "Authorization: Bearer <token>"
        2. This function validates token signature and expiration
        3. Returns user info (user_id, email, etc.)
        4. If invalid, raises 401 Unauthorized
    
    Args:
        credentials: Extracted from Authorization header by HTTPBearer
    
    Returns:
        dict: User information (user_id, email, etc.)
    
    Raises:
        HTTPException: 401 Unauthorized if token is invalid
    
    TODO: Implement JWT verification
        1. Decode token using SECRET_KEY from settings
        2. Verify signature (prevents tampering)
        3. Check expiration (token.exp < now = expired)
        4. Extract user_id from token payload
        5. Optionally: Fetch user from database
        6. Return user object
    
    Design Notes:
        - Currently returns placeholder (token only)
        - Will be implemented once auth/jwt.py is complete
        - Uses HTTPBearer automatic extraction (no manual header parsing)
    
    Security Considerations:
        - NEVER log the token (prevents token theft from logs)
        - Always verify signature (prevents forged tokens)
        - Check expiration (prevents replay attacks with old tokens)
        - Rate limit: Prevent brute force token guessing
    """
    # TODO: Implement JWT verification
    # from auth.jwt import decode_token
    # 
    # try:
    #     payload = decode_token(credentials.credentials)
    #     user_id = payload.get("user_id")
    #     
    #     if not user_id:
    #         raise HTTPException(
    #             status_code=status.HTTP_401_UNAUTHORIZED,
    #             detail="Invalid token: missing user_id"
    #         )
    #     
    #     return {"user_id": user_id, "email": payload.get("email")}
    # 
    # except jwt.ExpiredSignatureError:
    #     raise HTTPException(
    #         status_code=status.HTTP_401_UNAUTHORIZED,
    #         detail="Token expired"
    #     )
    # except jwt.InvalidTokenError:
    #     raise HTTPException(
    #         status_code=status.HTTP_401_UNAUTHORIZED,
    #         detail="Invalid token"
    #     )
    
    # Placeholder: Just return token for now
    # This allows routes to run without authentication
    token = credentials.credentials
    return {"token": token}


# ===== TYPED DEPENDENCY ALIAS =====
# Annotated type for CurrentUser dependency
# 
# Usage:
#     @router.get("/me")
#     async def get_me(user: CurrentUser):
#         return {"user_id": user["user_id"]}
# 
# Instead of:
#     @router.get("/me")
#     async def get_me(user: dict = Depends(get_current_user)):
#         return {"user_id": user["user_id"]}
# 
# Benefits:
#     - Cleaner syntax (less boilerplate)
#     - Type hints (IDE autocomplete)
#     - Consistent across all routes
CurrentUser = Annotated[dict, Depends(get_current_user)]
