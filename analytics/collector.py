"""
Metrics collector - record analytics events.
"""
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
from loguru import logger

from config import Database
from .models import MetricEvent


class MetricsCollector:
    """Collect and store metrics events."""
    
    def __init__(self):
        self.db = Database.get_database()
        self.collection = self.db.analytics_metrics
        self._ensure_indexes()
    
    def _ensure_indexes(self):
        """Create indexes for efficient queries."""
        try:
            # Index on timestamp for time-based queries
            self.collection.create_index("timestamp")
            
            # Index on endpoint for endpoint-specific metrics
            self.collection.create_index("endpoint")
            
            # Compound index for endpoint + timestamp
            self.collection.create_index([("endpoint", 1), ("timestamp", -1)])
            
            # Index on user_id for user analytics
            self.collection.create_index("user_id")
            
            # TTL index to auto-delete old metrics (30 days)
            self.collection.create_index(
                "timestamp",
                expireAfterSeconds=30 * 24 * 60 * 60  # 30 days
            )
            
            logger.debug("Analytics indexes created")
        except Exception as e:
            logger.warning(f"Failed to create analytics indexes: {e}")
    
    async def record_request(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        latency_ms: int,
        user_id: Optional[str] = None,
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Record a request metric.
        
        Args:
            endpoint: API endpoint path
            method: HTTP method
            status_code: HTTP status code
            latency_ms: Request latency in milliseconds
            user_id: Optional user ID
            error_message: Optional error message
            metadata: Optional additional metadata
        """
        event = MetricEvent(
            timestamp=datetime.utcnow(),
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            latency_ms=latency_ms,
            user_id=ObjectId(user_id) if user_id else None,
            error_message=error_message,
            metadata=metadata or {}
        )
        
        try:
            await self.collection.insert_one(event.dict(by_alias=True))
        except Exception as e:
            # Don't fail the request if metrics fail
            logger.error(f"Failed to record metric: {e}")
    
    async def get_metrics(
        self,
        endpoint: Optional[str] = None,
        hours: int = 24,
        limit: int = 1000
    ) -> list[dict]:
        """
        Get raw metrics events.
        
        Args:
            endpoint: Filter by endpoint (None = all)
            hours: Look back N hours
            limit: Max events to return
        
        Returns:
            List of metric events
        """
        query = {
            "timestamp": {"$gte": datetime.utcnow() - timedelta(hours=hours)}
        }
        
        if endpoint:
            query["endpoint"] = endpoint
        
        cursor = self.collection.find(query).sort("timestamp", -1).limit(limit)
        
        events = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            if doc.get("user_id"):
                doc["user_id"] = str(doc["user_id"])
            events.append(doc)
        
        return events
    
    async def count_requests(
        self,
        endpoint: Optional[str] = None,
        hours: int = 24
    ) -> int:
        """Count total requests."""
        query = {
            "timestamp": {"$gte": datetime.utcnow() - timedelta(hours=hours)}
        }
        
        if endpoint:
            query["endpoint"] = endpoint
        
        return await self.collection.count_documents(query)
    
    async def get_error_rate(
        self,
        endpoint: Optional[str] = None,
        hours: int = 24
    ) -> float:
        """
        Calculate error rate.
        
        Returns:
            Error rate as 0.0-1.0
        """
        total = await self.count_requests(endpoint, hours)
        
        if total == 0:
            return 0.0
        
        error_query = {
            "timestamp": {"$gte": datetime.utcnow() - timedelta(hours=hours)},
            "status_code": {"$gte": 400}
        }
        
        if endpoint:
            error_query["endpoint"] = endpoint
        
        errors = await self.collection.count_documents(error_query)
        
        return errors / total
    
    async def cleanup_old_metrics(self, days: int = 30):
        """
        Manually delete old metrics (beyond TTL).
        Usually not needed as MongoDB TTL handles this.
        """
        cutoff = datetime.utcnow() - timedelta(days=days)
        result = await self.collection.delete_many({"timestamp": {"$lt": cutoff}})
        
        logger.info(f"Deleted {result.deleted_count} old metric events")
        return result.deleted_count
