"""
STM manager - business logic.
"""
from typing import Optional, Dict, Any
from datetime import datetime
import json
from loguru import logger

from .models import SessionSTM
from .schemas import STMUpdateRequest, STMResponse, STMStatusResponse
from .storage import get_stm_storage
from utils import get_encryption_service


class STMManager:
    """Manage STM operations."""
    
    def __init__(self):
        self.storage = get_stm_storage()
        self.encryption = get_encryption_service()
    
    async def update_stm(
        self,
        user_id: str,
        request: STMUpdateRequest
    ) -> STMResponse:
        """
        Update STM data.
        If partial=True, merge with existing.
        If partial=False, replace completely.
        """
        device_id = request.device_id
        
        # Get existing STM (if any)
        existing_data = self.storage.get(user_id, device_id)
        
        if existing_data and request.partial:
            # Decrypt existing
            decrypted_json = self.encryption.decrypt(existing_data["encrypted_data"])
            existing_stm = SessionSTM.parse_raw(decrypted_json)
            
            # Merge updates
            if request.text_window:
                existing_stm.text_window = request.text_window
            if request.current_context:
                existing_stm.current_context = request.current_context
            if request.cross_app_context:
                existing_stm.cross_app_context = request.cross_app_context
            if request.behavioral_signals:
                existing_stm.behavioral_signals = request.behavioral_signals
            if request.mood_estimation:
                existing_stm.mood_estimation = request.mood_estimation
            
            existing_stm.last_updated = datetime.utcnow()
            stm = existing_stm
            
        else:
            # Create new STM
            stm = SessionSTM(
                user_id=user_id,
                device_id=device_id,
                text_window=request.text_window or SessionSTM.__fields__['text_window'].default_factory(),
                current_context=request.current_context or SessionSTM.__fields__['current_context'].default_factory(),
                cross_app_context=request.cross_app_context or SessionSTM.__fields__['cross_app_context'].default_factory(),
                behavioral_signals=request.behavioral_signals or SessionSTM.__fields__['behavioral_signals'].default_factory(),
                mood_estimation=request.mood_estimation or SessionSTM.__fields__['mood_estimation'].default_factory(),
                created_at=datetime.utcnow(),
                last_updated=datetime.utcnow()
            )
        
        # Serialize and encrypt
        stm_json = stm.json()
        encrypted_data = self.encryption.encrypt(stm_json)
        size_bytes = len(encrypted_data.encode('utf-8'))
        
        # Store
        self.storage.set(user_id, device_id, encrypted_data, size_bytes)
        
        logger.info(f"STM updated: user={user_id}, device={device_id}, size={size_bytes}")
        
        return STMResponse(
            stm=stm,
            size_bytes=size_bytes,
            encrypted=True
        )
    
    async def get_stm(
        self,
        user_id: str,
        device_id: Optional[str] = None
    ) -> Optional[STMResponse]:
        """
        Get STM data.
        If device_id is None, return latest device.
        """
        data = self.storage.get(user_id, device_id)
        
        if not data:
            return None
        
        # If multiple devices, get most recent
        if isinstance(data, dict) and not device_id:
            # data is {device_id: {encrypted_data, ...}}
            # Get most recently updated
            latest_device_id = max(
                data.keys(),
                key=lambda d: data[d]["last_updated"]
            )
            data = data[latest_device_id]
        
        # Decrypt
        decrypted_json = self.encryption.decrypt(data["encrypted_data"])
        stm = SessionSTM.parse_raw(decrypted_json)
        
        return STMResponse(
            stm=stm,
            size_bytes=data["size_bytes"],
            encrypted=True
        )
    
    async def clear_stm(
        self,
        user_id: str,
        device_id: Optional[str] = None
    ) -> int:
        """
        Clear STM data.
        Returns: number of devices cleared
        """
        count = self.storage.delete(user_id, device_id)
        logger.info(f"STM cleared: user={user_id}, devices={count}")
        return count
    
    async def get_status(self, user_id: str) -> STMStatusResponse:
        """Get STM status for user."""
        status = self.storage.get_status(user_id)
        
        return STMStatusResponse(
            user_id=user_id,
            devices=status["devices"],
            total_size_bytes=status["total_size_bytes"],
            max_size_bytes=status["max_size_bytes"]
        )
    
    async def cleanup_user_stm(self, user_id: str):
        """
        Cleanup STM on user logout.
        Called by auth service.
        """
        count = await self.clear_stm(user_id)
        logger.info(f"STM auto-cleanup on logout: user={user_id}, cleared={count}")
