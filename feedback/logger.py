"""
Feedback logger - store events in MongoDB.
"""
from typing import Optional
from datetime import datetime, timedelta
from bson import ObjectId
from loguru import logger

from config import Database
from .models import FeedbackEvent


class FeedbackLogger:
    """Log feedback events to MongoDB."""
    
    def __init__(self):
        self.db = Database.get_database()
        self.collection = self.db.feedback_events
        self._ensure_indexes()
    
    def _ensure_indexes(self):
        """Create indexes for efficient queries."""
        try:
            # Index on user_id for user-specific queries
            self.collection.create_index("user_id")
            
            # Index on timestamp for time-based queries
            self.collection.create_index("timestamp")
            
            # Compound index for user + timestamp
            self.collection.create_index([("user_id", 1), ("timestamp", -1)])
            
            # Index on action for filtering
            self.collection.create_index("action")
            
            # TTL index to auto-delete old feedback (90 days)
            self.collection.create_index(
                "timestamp",
                expireAfterSeconds=90 * 24 * 60 * 60  # 90 days
            )
            
            logger.debug("Feedback indexes created")
        except Exception as e:
            logger.warning(f"Failed to create feedback indexes: {e}")
    
    async def log_feedback(
        self,
        user_id: str,
        device_id: str,
        suggestion_id: str,
        action: str,
        suggestion_text: str,
        suggestion_source: str,
        context_before: str = "",
        context_after: str = "",
        user_edit: Optional[str] = None,
        latency_ms: int = 0,
        metadata: Optional[dict] = None
    ) -> str:
        """
        Log a feedback event.
        
        Returns:
            Feedback event ID
        """
        event = FeedbackEvent(
            user_id=ObjectId(user_id),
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
        
        # Insert into MongoDB
        result = await self.collection.insert_one(event.dict(by_alias=True))
        
        logger.info(
            f"Feedback logged: user={user_id}, action={action}, "
            f"source={suggestion_source}, suggestion='{suggestion_text[:30]}...'"
        )
        
        return str(result.inserted_id)
    
    async def get_user_feedback(
        self,
        user_id: str,
        limit: int = 100,
        action: Optional[str] = None,
        days: int = 30
    ) -> list[dict]:
        """
        Get feedback events for a user.
        
        Args:
            user_id: User ID
            limit: Max events to return
            action: Filter by action (accepted, rejected, etc.)
            days: Look back N days
        
        Returns:
            List of feedback events
        """
        query = {
            "user_id": ObjectId(user_id),
            "timestamp": {"$gte": datetime.utcnow() - timedelta(days=days)}
        }
        
        if action:
            query["action"] = action
        
        cursor = self.collection.find(query).sort("timestamp", -1).limit(limit)
        
        events = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            doc["user_id"] = str(doc["user_id"])
            events.append(doc)
        
        return events
    
    async def count_feedback(
        self,
        user_id: str,
        action: Optional[str] = None,
        days: int = 30
    ) -> int:
        """Count feedback events."""
        query = {
            "user_id": ObjectId(user_id),
            "timestamp": {"$gte": datetime.utcnow() - timedelta(days=days)}
        }
        
        if action:
            query["action"] = action
        
        return await self.collection.count_documents(query)
    
    async def delete_old_feedback(self, days: int = 90):
        """
        Manually delete old feedback (beyond TTL).
        Usually not needed as MongoDB TTL handles this.
        """
        cutoff = datetime.utcnow() - timedelta(days=days)
        result = await self.collection.delete_many({"timestamp": {"$lt": cutoff}})
        
        logger.info(f"Deleted {result.deleted_count} old feedback events")
        return result.deleted_count
