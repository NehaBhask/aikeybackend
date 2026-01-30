"""
JWT token creation and verification.
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
import uuid
from config import get_settings

settings = get_settings()


class JWTService:
    """Handle JWT operations."""
    
    @staticmethod
    def create_access_token(
        user_id: str,
        email: str,
        jti: Optional[str] = None
    ) -> tuple[str, str]:
        """
        Create access token.
        Returns: (token, jti)
        """
        if jti is None:
            jti = str(uuid.uuid4())
        
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        expire = datetime.utcnow() + expires_delta
        
        payload = {
            "sub": user_id,  # Subject (user ID)
            "email": email,
            "exp": expire,
            "iat": datetime.utcnow(),
            "jti": jti,  # JWT ID (for revocation)
            "type": "access"
        }
        
        token = jwt.encode(
            payload,
            settings.SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
        
        return token, jti
    
    @staticmethod
    def create_refresh_token(
        user_id: str,
        jti: Optional[str] = None
    ) -> tuple[str, str, datetime]:
        """
        Create refresh token.
        Returns: (token, jti, expires_at)
        """
        if jti is None:
            jti = str(uuid.uuid4())
        
        expires_delta = timedelta(days=90)
        expire = datetime.utcnow() + expires_delta
        
        payload = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "jti": jti,
            "type": "refresh"
        }
        
        token = jwt.encode(
            payload,
            settings.SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
        
        return token, jti, expire
    
    @staticmethod
    def verify_token(token: str, token_type: str = "access") -> Dict[str, Any]:
        """
        Verify and decode token.
        Raises: jwt.ExpiredSignatureError, jwt.InvalidTokenError
        """
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            
            # Verify token type
            if payload.get("type") != token_type:
                raise jwt.InvalidTokenError(f"Invalid token type. Expected {token_type}")
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise
        except jwt.InvalidTokenError:
            raise
    
    @staticmethod
    def get_user_id_from_token(token: str) -> str:
        """Extract user ID from token without full verification."""
        try:
            # Decode without verification to get user_id
            payload = jwt.decode(
                token,
                options={"verify_signature": False}
            )
            return payload.get("sub")
        except:
            return None
