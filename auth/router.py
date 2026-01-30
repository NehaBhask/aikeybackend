"""
Authentication API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List
import jwt as pyjwt

from config import get_db
from .schemas import (
    RegisterRequest,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    AuthResponse,
    UserResponse,
    SessionResponse
)
from .service import AuthService
from .jwt import JWTService
from core.exceptions import AuthenticationError, credentials_exception


router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()


# Dependency: Get auth service
async def get_auth_service(db = Depends(get_db)) -> AuthService:
    """Get auth service instance."""
    return AuthService(db)


# Dependency: Get current user from JWT
async def get_current_user_data(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> tuple[str, str]:
    """
    Verify JWT and return (user_id, jti).
    Raises 401 if invalid.
    """
    try:
        token = credentials.credentials
        payload = JWTService.verify_token(token, token_type="access")
        
        user_id = payload["sub"]
        jti = payload["jti"]
        
        # Verify session is still active
        session = await auth_service.sessions_collection.find_one({
            "access_token_jti": jti,
            "is_active": True
        })
        
        if not session:
            raise credentials_exception()
        
        return user_id, jti
        
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except pyjwt.InvalidTokenError:
        raise credentials_exception()
    except Exception:
        raise credentials_exception()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Register new user.
    
    - Creates user account
    - Starts first session
    - Returns JWT tokens
    """
    try:
        user, access_token, refresh_token = await auth_service.register_user(request)
        
        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=30 * 24 * 60 * 60,  # 30 days in seconds
            user=user
        )
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/login", response_model=AuthResponse)
async def login(
    request: LoginRequest,
    http_request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Login user.
    
    - Verifies credentials
    - Creates session
    - Returns JWT tokens
    - Supports multi-device login
    """
    try:
        # Extract IP and user agent
        ip_address = http_request.client.host if http_request.client else None
        user_agent = http_request.headers.get("user-agent")
        
        user, access_token, refresh_token = await auth_service.login_user(
            request,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=30 * 24 * 60 * 60,
            user=user
        )
        
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/logout")
async def logout(
    request: LogoutRequest,
    user_data: tuple = Depends(get_current_user_data),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Logout user.
    
    - Single device: logout current session
    - Specific device: logout by device_id
    - All devices: logout all sessions
    - Auto-clears STM on logout
    """
    user_id, current_jti = user_data
    
    try:
        count = await auth_service.logout_user(
            user_id=user_id,
            current_jti=current_jti,
            device_id=request.device_id,
            all_devices=request.all_devices
        )
        
        # Clear STM on logout
        from stm import STMManager
        stm_manager = STMManager()
        stm_cleared = await stm_manager.clear_stm(
            user_id=user_id,
            device_id=request.device_id if not request.all_devices else None
        )
        
        return {
            "message": "Logged out successfully",
            "sessions_invalidated": count,
            "stm_devices_cleared": stm_cleared
        }
        
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/refresh", response_model=dict)
async def refresh_token(
    request: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Refresh access token.
    
    - Uses refresh token
    - Returns new access token
    - Refresh token remains valid
    """
    try:
        new_access_token, user_id = await auth_service.refresh_access_token(
            request.refresh_token
        )
        
        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": 30 * 24 * 60 * 60
        }
        
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/me", response_model=UserResponse)
async def get_me(
    user_data: tuple = Depends(get_current_user_data),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Get current user info.
    
    - Requires valid JWT
    - Returns user profile
    """
    user_id, _ = user_data
    
    try:
        user = await auth_service.get_current_user(user_id)
        return user
        
    except AuthenticationError as e:
        raise credentials_exception()
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/sessions", response_model=List[SessionResponse])
async def get_sessions(
    user_data: tuple = Depends(get_current_user_data),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Get all active sessions for current user.
    
    - Shows all devices
    - Indicates current session
    """
    user_id, current_jti = user_data
    
    try:
        sessions = await auth_service.get_user_sessions(user_id, current_jti)
        return sessions
        
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
