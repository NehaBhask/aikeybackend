"""
In-memory STM storage.
RAM-only, deleted on logout or server restart.
"""
from typing import Dict, Optional, Any
from datetime import datetime
from loguru import logger
import json
import sys

from config import get_settings

settings = get_settings()


class STMStorage:
    """In-memory STM storage."""
    
    def __init__(self):
        # Structure: {user_id: {device_id: {encrypted_data, last_updated, size_bytes}}}
        self._storage: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self._max_size_per_user = settings.MAX_STM_SIZE_MB * 1024 * 1024  # Convert MB to bytes
    
    def set(
        self,
        user_id: str,
        device_id: str,
        encrypted_data: str,
        size_bytes: int
    ):
        """Store encrypted STM data."""
        # Check user doesn't exist
        if user_id not in self._storage:
            self._storage[user_id] = {}
        
        # Check size limit
        current_user_size = self.get_user_total_size(user_id)
        if device_id in self._storage[user_id]:
            current_user_size -= self._storage[user_id][device_id]["size_bytes"]
        
        if current_user_size + size_bytes > self._max_size_per_user:
            raise ValueError(
                f"STM size limit exceeded. "
                f"Current: {current_user_size}, "
                f"Adding: {size_bytes}, "
                f"Max: {self._max_size_per_user}"
            )
        
        # Store
        self._storage[user_id][device_id] = {
            "encrypted_data": encrypted_data,
            "last_updated": datetime.utcnow(),
            "size_bytes": size_bytes
        }
        
        logger.debug(f"STM stored: user={user_id}, device={device_id}, size={size_bytes}")
    
    def get(
        self,
        user_id: str,
        device_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get encrypted STM data.
        If device_id is None, return all devices for user.
        """
        if user_id not in self._storage:
            return None
        
        if device_id:
            return self._storage[user_id].get(device_id)
        else:
            # Return all devices
            return self._storage[user_id]
    
    def delete(
        self,
        user_id: str,
        device_id: Optional[str] = None
    ) -> int:
        """
        Delete STM data.
        If device_id is None, delete all devices for user.
        Returns: number of devices cleared
        """
        if user_id not in self._storage:
            return 0
        
        if device_id:
            if device_id in self._storage[user_id]:
                del self._storage[user_id][device_id]
                logger.info(f"STM cleared: user={user_id}, device={device_id}")
                
                # Clean up empty user entry
                if not self._storage[user_id]:
                    del self._storage[user_id]
                
                return 1
            return 0
        else:
            # Delete all devices
            count = len(self._storage[user_id])
            del self._storage[user_id]
            logger.info(f"STM cleared: user={user_id}, all devices ({count})")
            return count
    
    def get_user_total_size(self, user_id: str) -> int:
        """Get total STM size for user across all devices."""
        if user_id not in self._storage:
            return 0
        
        total = sum(
            device_data["size_bytes"]
            for device_data in self._storage[user_id].values()
        )
        return total
    
    def get_status(self, user_id: str) -> Dict[str, Any]:
        """Get STM status for user."""
        if user_id not in self._storage:
            return {
                "devices": {},
                "total_size_bytes": 0,
                "max_size_bytes": self._max_size_per_user
            }
        
        devices = {}
        for device_id, device_data in self._storage[user_id].items():
            devices[device_id] = {
                "size_bytes": device_data["size_bytes"],
                "last_updated": device_data["last_updated"].isoformat()
            }
        
        return {
            "devices": devices,
            "total_size_bytes": self.get_user_total_size(user_id),
            "max_size_bytes": self._max_size_per_user
        }
    
    def get_all_user_ids(self) -> list:
        """Get all user IDs with STM data."""
        return list(self._storage.keys())
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """Get memory usage statistics."""
        total_users = len(self._storage)
        total_devices = sum(len(devices) for devices in self._storage.values())
        total_size = sum(
            self.get_user_total_size(user_id)
            for user_id in self._storage.keys()
        )
        
        return {
            "total_users": total_users,
            "total_devices": total_devices,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2)
        }


# Global singleton
_stm_storage = None


def get_stm_storage() -> STMStorage:
    """Get STM storage singleton."""
    global _stm_storage
    if _stm_storage is None:
        _stm_storage = STMStorage()
        logger.info("✅ STM storage initialized (RAM)")
    return _stm_storage
