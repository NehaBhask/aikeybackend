"""
Feedback logger - stores feedback events to MongoDB.
"""
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
from loguru import logger

from config import Database
from .models import FeedbackEvent


class FeedbackLogger:
    """Log and retrieve user feedback events."""
    
    def __init__(self):
        self._db = None
        self._collection = None
    
    @property
    def db(self):
        """Lazy database access."""
        if self._db is None:
            self._db = Database.get_database()
        return self._db
    
    @property
    def collection(self):
        """Lazy collection access."""
        if self._collection is None:
            if self.db is None:
                logger.warning("Database not available for feedback logger")
                return None
            self._collection = self.db.feedback_events
        return self._collection
    
    async def log_feedback(
        self,
        user_id: str,
        device_id: str,
        suggestion_id: str,
        action: str,
        suggestion_text: str,
        suggestion_source: str,
        context_before: str,
        context_after: str = "",
        user_edit: Optional[str] = None,
        latency_ms: int = 0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Log a feedback event.
        
        Returns:
            Feedback event ID
        """
        if self.collection is None:
            logger.error("Cannot log feedback: database not available")
            raise RuntimeError("Database not available")
        
        event = FeedbackEvent(
            user_id=user_id,
            device_id=device_id,
            suggestion_id=suggestion_id,
            action=action,
            suggestion_text=suggestion_text,
            suggestion_source=suggestion_source,
            context_before=context_before,
            context_after=context_after,
            user_edit=user_edit,
            latency_ms=latency_ms,
            timestamp=datetime.utcnow(),
            metadata=metadata or {}
        )
        
        try:
            result = await self.collection.insert_one(event.dict(by_alias=True, exclude_none=True))
            logger.debug(f"Logged feedback event: {result.inserted_id}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Failed to log feedback: {e}")
            raise
    
    async def get_user_feedback(
        self,
        user_id: str,
        limit: int = 50,
        action: Optional[str] = None,
        days: int = 30
    ) -> list:
        """
        Get feedback history for a user.
        
        Args:
            user_id: User ID
            limit: Max events to return
            action: Filter by action (accepted, rejected, ignored, edited)
            days: Look back N days
        
        Returns:
            List of feedback events
        """
        if self.collection is None:
            logger.warning("Cannot get feedback: database not available")
            return []
        
        query = {
            "user_id": user_id,
            "timestamp": {"$gte": datetime.utcnow() - timedelta(days=days)}
        }
        
        if action:
            query["action"] = action
        
        try:
            cursor = self.collection.find(query).sort("timestamp", -1).limit(limit)
            events = []
            async for doc in cursor:
                doc["_id"] = str(doc["_id"])
                events.append(doc)
            return events
        except Exception as e:
            logger.error(f"Failed to get feedback: {e}")
            return []
    
    async def count_feedback(
        self,
        user_id: str,
        action: Optional[str] = None,
        days: int = 30
    ) -> int:
        """Count feedback events for a user."""
        if self.collection is None:
            return 0
        
        query = {
            "user_id": user_id,
            "timestamp": {"$gte": datetime.utcnow() - timedelta(days=days)}
        }
        
        if action:
            query["action"] = action
        
        try:
            return await self.collection.count_documents(query)
        except Exception as e:
            logger.error(f"Failed to count feedback: {e}")
            return 0
