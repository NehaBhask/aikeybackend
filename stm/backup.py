"""
Backup service for STM crash recovery.
Periodically saves encrypted STM to disk.
"""
import asyncio
import json
import os
from pathlib import Path
from datetime import datetime
from loguru import logger

from .storage import get_stm_storage
from utils import get_encryption_service


class STMBackupService:
    """Background service to backup STM to disk."""
    
    def __init__(self, backup_dir: str = "data/stm_backup"):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.backup_file = self.backup_dir / "stm_backup.enc"
        
        self.storage = get_stm_storage()
        self.encryption = get_encryption_service()
        
        self.backup_interval_seconds = 60  # Backup every minute
        self._task = None
    
    async def start(self):
        """Start background backup task."""
        if self._task is None:
            self._task = asyncio.create_task(self._backup_loop())
            logger.info(f"✅ STM backup service started (every {self.backup_interval_seconds}s)")
    
    async def stop(self):
        """Stop background backup task."""
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            logger.info("STM backup service stopped")
    
    async def _backup_loop(self):
        """Background loop to backup STM."""
        while True:
            try:
                await asyncio.sleep(self.backup_interval_seconds)
                await self.backup_to_disk()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"STM backup error: {e}")
    
    async def backup_to_disk(self):
        """Backup current STM state to encrypted file."""
        try:
            # Get all STM data from storage
            all_user_ids = self.storage.get_all_user_ids()
            
            if not all_user_ids:
                logger.debug("No STM data to backup")
                return
            
            # Collect all data (already encrypted)
            backup_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "users": {}
            }
            
            for user_id in all_user_ids:
                user_data = self.storage.get(user_id)
                if user_data:
                    backup_data["users"][user_id] = {
                        device_id: {
                            "encrypted_data": device_data["encrypted_data"],
                            "last_updated": device_data["last_updated"].isoformat(),
                            "size_bytes": device_data["size_bytes"]
                        }
                        for device_id, device_data in user_data.items()
                    }
            
            # Serialize to JSON
            json_data = json.dumps(backup_data)
            
            # Double encrypt (backup file encryption)
            encrypted_backup = self.encryption.encrypt(json_data)
            
            # Write to file
            with open(self.backup_file, 'w') as f:
                f.write(encrypted_backup)
            
            logger.debug(f"STM backed up: {len(all_user_ids)} users")
            
        except Exception as e:
            logger.error(f"Failed to backup STM: {e}")
    
    async def restore_from_disk(self):
        """Restore STM from backup file on server restart."""
        try:
            if not self.backup_file.exists():
                logger.info("No STM backup file found")
                return
            
            # Read encrypted backup
            with open(self.backup_file, 'r') as f:
                encrypted_backup = f.read()
            
            # Decrypt backup file
            json_data = self.encryption.decrypt(encrypted_backup)
            backup_data = json.loads(json_data)
            
            # Restore to storage
            restored_count = 0
            for user_id, user_devices in backup_data["users"].items():
                for device_id, device_data in user_devices.items():
                    self.storage.set(
                        user_id=user_id,
                        device_id=device_id,
                        encrypted_data=device_data["encrypted_data"],
                        size_bytes=device_data["size_bytes"]
                    )
                    restored_count += 1
            
            logger.info(f"✅ STM restored from backup: {restored_count} devices")
            
        except Exception as e:
            logger.error(f"Failed to restore STM: {e}")


# Global instance
_backup_service = None


def get_backup_service() -> STMBackupService:
    """Get backup service singleton."""
    global _backup_service
    if _backup_service is None:
        _backup_service = STMBackupService()
    return _backup_service
