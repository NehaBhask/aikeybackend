"""
Authentication business logic.
"""
from datetime import datetime, timedelta
from typing import Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import uuid
from loguru import logger

from .models import UserModel, SessionModel
from .schemas import RegisterRequest, LoginRequest, UserResponse, SessionResponse
from .jwt import JWTService
from .password import PasswordService
from core.exceptions import AuthenticationError, bad_request_exception


class AuthService:
    """Authentication service."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.users_collection = db.users
        self.sessions_collection = db.sessions
    
    async def register_user(
        self,
        request: RegisterRequest
    ) -> tuple[UserResponse, str, str]:
        """
        Register new user.
        Returns: (user, access_token, refresh_token)
        """
        # Check if user exists
        existing_user = await self.users_collection.find_one({"email": request.email})
        if existing_user:
            raise bad_request_exception("Email already registered")
        
        # Hash password
        password_hash = PasswordService.hash_password(request.password)
        
        # Create user
        user_data = {
            "email": request.email,
            "password_hash": password_hash,
            "full_name": request.full_name,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "last_login_at": datetime.utcnow(),
            "accept_terms": request.accept_terms,
            "accept_privacy": request.accept_privacy,
        }
        
        result = await self.users_collection.insert_one(user_data)
        user_id = str(result.inserted_id)
        
        logger.info(f"✅ User registered: {request.email} (ID: {user_id})")
        
        # Create session
        device_id = str(uuid.uuid4())
        access_token, refresh_token = await self._create_session(
            user_id=user_id,
            email=request.email,
            device_id=device_id,
            device_name=request.device_name,
            device_platform=request.device_platform
        )
        
        # Return user response
        user_response = UserResponse(
            id=user_id,
            email=request.email,
            full_name=request.full_name,
            is_active=True,
            created_at=user_data["created_at"],
            last_login_at=user_data["last_login_at"]
        )
        
        return user_response, access_token, refresh_token
    
    async def login_user(
        self,
        request: LoginRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> tuple[UserResponse, str, str]:
        """
        Login user.
        Returns: (user, access_token, refresh_token)
        """
        # Find user
        user_doc = await self.users_collection.find_one({"email": request.email})
        if not user_doc:
            raise AuthenticationError("Invalid email or password")
        
        # Verify password
        if not PasswordService.verify_password(request.password, user_doc["password_hash"]):
            raise AuthenticationError("Invalid email or password")
        
        # Check if user is active
        if not user_doc.get("is_active", True):
            raise AuthenticationError("Account is deactivated")
        
        user_id = str(user_doc["_id"])
        
        # Update last login
        await self.users_collection.update_one(
            {"_id": user_doc["_id"]},
            {"$set": {"last_login_at": datetime.utcnow()}}
        )
        
        # Generate or use device_id
        device_id = request.device_id or str(uuid.uuid4())
        
        # Check for existing session on this device
        existing_session = await self.sessions_collection.find_one({
            "user_id": user_doc["_id"],
            "device_id": device_id,
            "is_active": True
        })
        
        if existing_session:
            # Invalidate old session
            await self.sessions_collection.update_one(
                {"_id": existing_session["_id"]},
                {"$set": {"is_active": False}}
            )
        
        # Create new session
        access_token, refresh_token = await self._create_session(
            user_id=user_id,
            email=user_doc["email"],
            device_id=device_id,
            device_name=request.device_name,
            device_platform=request.device_platform,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        logger.info(f"✅ User logged in: {request.email} ({request.device_platform})")
        
        # Return user response
        user_response = UserResponse(
            id=user_id,
            email=user_doc["email"],
            full_name=user_doc["full_name"],
            is_active=user_doc.get("is_active", True),
            created_at=user_doc["created_at"],
            last_login_at=datetime.utcnow()
        )
        
        return user_response, access_token, refresh_token
    
    async def logout_user(
        self,
        user_id: str,
        current_jti: str,
        device_id: Optional[str] = None,
        all_devices: bool = False
    ) -> int:
        """
        Logout user.
        Returns: number of sessions invalidated
        """
        user_oid = ObjectId(user_id)
        
        if all_devices:
            # Logout from all devices
            result = await self.sessions_collection.update_many(
                {"user_id": user_oid, "is_active": True},
                {"$set": {"is_active": False}}
            )
            count = result.modified_count
            logger.info(f"✅ User {user_id} logged out from {count} devices")
            
        elif device_id:
            # Logout specific device
            result = await self.sessions_collection.update_many(
                {"user_id": user_oid, "device_id": device_id, "is_active": True},
                {"$set": {"is_active": False}}
            )
            count = result.modified_count
            
        else:
            # Logout current session only
            result = await self.sessions_collection.update_one(
                {"user_id": user_oid, "access_token_jti": current_jti, "is_active": True},
                {"$set": {"is_active": False}}
            )
            count = result.modified_count
        
        return count
    
    async def refresh_access_token(
        self,
        refresh_token: str
    ) -> tuple[str, str]:
        """
        Refresh access token using refresh token.
        Returns: (new_access_token, user_id)
        """
        # Verify refresh token
        try:
            payload = JWTService.verify_token(refresh_token, token_type="refresh")
        except Exception as e:
            raise AuthenticationError(f"Invalid refresh token: {str(e)}")
        
        user_id = payload["sub"]
        refresh_jti = payload["jti"]
        
        # Find session with this refresh token
        session = await self.sessions_collection.find_one({
            "user_id": ObjectId(user_id),
            "refresh_token_jti": refresh_jti,
            "is_active": True
        })
        
        if not session:
            raise AuthenticationError("Session not found or expired")
        
        # Get user email
        user_doc = await self.users_collection.find_one({"_id": ObjectId(user_id)})
        if not user_doc:
            raise AuthenticationError("User not found")
        
        # Generate new access token (keep same jti or generate new)
        new_access_token, new_access_jti = JWTService.create_access_token(
            user_id=user_id,
            email=user_doc["email"]
        )
        
        # Update session with new access token jti
        await self.sessions_collection.update_one(
            {"_id": session["_id"]},
            {
                "$set": {
                    "access_token_jti": new_access_jti,
                    "last_accessed_at": datetime.utcnow()
                }
            }
        )
        
        return new_access_token, user_id
    
    async def get_current_user(self, user_id: str) -> UserResponse:
        """Get current user from token."""
        user_doc = await self.users_collection.find_one({"_id": ObjectId(user_id)})
        if not user_doc:
            raise AuthenticationError("User not found")
        
        return UserResponse(
            id=str(user_doc["_id"]),
            email=user_doc["email"],
            full_name=user_doc["full_name"],
            is_active=user_doc.get("is_active", True),
            created_at=user_doc["created_at"],
            last_login_at=user_doc.get("last_login_at")
        )
    
    async def get_user_sessions(
        self,
        user_id: str,
        current_jti: str
    ) -> List[SessionResponse]:
        """Get all active sessions for user."""
        sessions = await self.sessions_collection.find({
            "user_id": ObjectId(user_id),
            "is_active": True
        }).to_list(length=100)
        
        return [
            SessionResponse(
                session_id=str(session["_id"]),
                device_name=session["device_name"],
                device_platform=session["device_platform"],
                created_at=session["created_at"],
                last_accessed_at=session["last_accessed_at"],
                is_current=(session["access_token_jti"] == current_jti)
            )
            for session in sessions
        ]
    
    async def _create_session(
        self,
        user_id: str,
        email: str,
        device_id: str,
        device_name: str,
        device_platform: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> tuple[str, str]:
        """
        Create session and return tokens.
        Returns: (access_token, refresh_token)
        """
        # Generate tokens
        access_token, access_jti = JWTService.create_access_token(user_id, email)
        refresh_token, refresh_jti, expires_at = JWTService.create_refresh_token(user_id)
        
        # Create session document
        session_data = {
            "user_id": ObjectId(user_id),
            "device_id": device_id,
            "device_name": device_name,
            "device_platform": device_platform,
            "access_token_jti": access_jti,
            "refresh_token_jti": refresh_jti,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "created_at": datetime.utcnow(),
            "last_accessed_at": datetime.utcnow(),
            "expires_at": expires_at,
            "is_active": True
        }
        
        await self.sessions_collection.insert_one(session_data)
        
        # Cleanup old sessions (keep max 10 per user)
        await self._cleanup_old_sessions(user_id)
        
        return access_token, refresh_token
    
    async def _cleanup_old_sessions(self, user_id: str):
        """Keep only 10 most recent active sessions per user."""
        sessions = await self.sessions_collection.find({
            "user_id": ObjectId(user_id),
            "is_active": True
        }).sort("created_at", -1).to_list(length=100)
        
        if len(sessions) > 10:
            # Deactivate oldest sessions
            old_session_ids = [s["_id"] for s in sessions[10:]]
            await self.sessions_collection.update_many(
                {"_id": {"$in": old_session_ids}},
                {"$set": {"is_active": False}}
            )
