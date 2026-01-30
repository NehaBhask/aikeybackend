"""
Statistics aggregator - calculate feedback metrics.
"""
from typing import Dict, Optional
from datetime import datetime, timedelta
from bson import ObjectId
from loguru import logger

from config import Database
from .models import UserFeedbackStats


class StatisticsAggregator:
    """Aggregate feedback statistics."""
    
    def __init__(self):
        self.db = Database.get_database()
        self.feedback_collection = self.db.feedback_events
        self.stats_collection = self.db.user_feedback_stats
    
    async def update_user_stats(self, user_id: str, days: int = 30):
        """
        Update aggregated stats for a user.
        Recalculates from feedback events.
        
        Args:
            user_id: User ID
            days: Look back N days
        """
        user_oid = ObjectId(user_id)
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Aggregate feedback events
        pipeline = [
            {
                "$match": {
                    "user_id": user_oid,
                    "timestamp": {"$gte": cutoff}
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total": {"$sum": 1},
                    "accepted": {
                        "$sum": {"$cond": [{"$eq": ["$action", "accepted"]}, 1, 0]}
                    },
                    "rejected": {
                        "$sum": {"$cond": [{"$eq": ["$action", "rejected"]}, 1, 0]}
                    },
                    "ignored": {
                        "$sum": {"$cond": [{"$eq": ["$action", "ignored"]}, 1, 0]}
                    },
                    "edited": {
                        "$sum": {"$cond": [{"$eq": ["$action", "edited"]}, 1, 0]}
                    },
                    "ngram_accepted": {
                        "$sum": {
                            "$cond": [
                                {
                                    "$and": [
                                        {"$eq": ["$action", "accepted"]},
                                        {"$eq": ["$suggestion_source", "ngram"]}
                                    ]
                                },
                                1,
                                0
                            ]
                        }
                    },
                    "llm_accepted": {
                        "$sum": {
                            "$cond": [
                                {
                                    "$and": [
                                        {"$eq": ["$action", "accepted"]},
                                        {"$eq": ["$suggestion_source", "llm"]}
                                    ]
                                },
                                1,
                                0
                            ]
                        }
                    },
                    "hybrid_accepted": {
                        "$sum": {
                            "$cond": [
                                {
                                    "$and": [
                                        {"$eq": ["$action", "accepted"]},
                                        {"$eq": ["$suggestion_source", "hybrid"]}
                                    ]
                                },
                                1,
                                0
                            ]
                        }
                    },
                    "avg_latency": {"$avg": "$latency_ms"}
                }
            }
        ]
        
        result = await self.feedback_collection.aggregate(pipeline).to_list(length=1)
        
        if result:
            data = result[0]
            
            # Calculate acceptance rate
            total = data.get("total", 0)
            accepted = data.get("accepted", 0)
            acceptance_rate = accepted / total if total > 0 else 0.0
            
            # Create stats document
            stats = UserFeedbackStats(
                user_id=user_oid,
                total_suggestions=total,
                accepted_count=accepted,
                rejected_count=data.get("rejected", 0),
                ignored_count=data.get("ignored", 0),
                edited_count=data.get("edited", 0),
                ngram_accepted=data.get("ngram_accepted", 0),
                llm_accepted=data.get("llm_accepted", 0),
                hybrid_accepted=data.get("hybrid_accepted", 0),
                avg_latency_ms=data.get("avg_latency", 0.0),
                acceptance_rate=acceptance_rate,
                last_updated=datetime.utcnow()
            )
            
            # Upsert into stats collection
            await self.stats_collection.update_one(
                {"user_id": user_oid},
                {"$set": stats.dict(by_alias=True)},
                upsert=True
            )
            
            logger.info(
                f"Stats updated for user {user_id}: "
                f"{accepted}/{total} accepted ({acceptance_rate:.1%})"
            )
            
            return stats
        
        else:
            # No feedback yet
            logger.debug(f"No feedback data for user {user_id}")
            return None
    
    async def get_user_stats(self, user_id: str) -> Optional[Dict]:
        """
        Get cached stats for a user.
        Returns None if not found.
        """
        user_oid = ObjectId(user_id)
        
        stats_doc = await self.stats_collection.find_one({"user_id": user_oid})
        
        if stats_doc:
            stats_doc["_id"] = str(stats_doc["_id"])
            stats_doc["user_id"] = str(stats_doc["user_id"])
            return stats_doc
        
        return None
    
    async def get_or_update_stats(self, user_id: str, days: int = 30) -> Optional[Dict]:
        """
        Get stats, or update if stale.
        
        Stats are stale if > 1 hour old.
        """
        stats = await self.get_user_stats(user_id)
        
        if stats:
            last_updated = stats.get("last_updated")
            if last_updated:
                age = (datetime.utcnow() - last_updated).total_seconds()
                if age < 3600:  # Less than 1 hour old
                    return stats
        
        # Update stats
        updated_stats = await self.update_user_stats(user_id, days)
        
        if updated_stats:
            return updated_stats.dict()
        
        return None
