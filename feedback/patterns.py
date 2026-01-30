"""
Pattern extraction from feedback.
"""
from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from collections import Counter
from bson import ObjectId
from loguru import logger

from config import Database


class PatternExtractor:
    """Extract patterns from user feedback."""
    
    def __init__(self):
        self.db = Database.get_database()
        self.feedback_collection = self.db.feedback_events
    
    async def extract_patterns(
        self,
        user_id: str,
        days: int = 30
    ) -> Dict:
        """
        Extract behavioral patterns from feedback.
        
        Returns:
            {
                "common_rejections": [...],
                "common_acceptances": [...],
                "preferred_source": str,
                "peak_performance_hours": [...],
                "insights_count": int
            }
        """
        user_oid = ObjectId(user_id)
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Get all feedback events
        cursor = self.feedback_collection.find({
            "user_id": user_oid,
            "timestamp": {"$gte": cutoff}
        })
        
        events = await cursor.to_list(length=1000)
        
        if not events:
            return {
                "common_rejections": [],
                "common_acceptances": [],
                "preferred_source": "unknown",
                "peak_performance_hours": [],
                "insights_count": 0
            }
        
        # Extract patterns
        rejections = []
        acceptances = []
        source_counts = Counter()
        hourly_acceptance = Counter()  # Hour -> acceptance count
        hourly_total = Counter()  # Hour -> total count
        
        for event in events:
            action = event.get("action")
            source = event.get("suggestion_source")
            text = event.get("suggestion_text", "")
            timestamp = event.get("timestamp")
            
            # Track rejections and acceptances
            if action == "rejected":
                rejections.append(text)
            elif action == "accepted":
                acceptances.append(text)
                source_counts[source] += 1
                
                # Track hourly performance
                if timestamp:
                    hour = timestamp.hour
                    hourly_acceptance[hour] += 1
            
            # Track hourly totals
            if timestamp:
                hourly_total[timestamp.hour] += 1
        
        # Find common patterns
        common_rejections = self._extract_common_patterns(rejections)
        common_acceptances = self._extract_common_patterns(acceptances)
        
        # Preferred source
        preferred_source = source_counts.most_common(1)[0][0] if source_counts else "unknown"
        
        # Peak performance hours (top 3 hours with best acceptance rate)
        peak_hours = []
        for hour in range(24):
            if hourly_total[hour] > 0:
                rate = hourly_acceptance[hour] / hourly_total[hour]
                peak_hours.append((hour, rate))
        
        # Sort by acceptance rate
        peak_hours.sort(key=lambda x: x[1], reverse=True)
        peak_performance_hours = [hour for hour, rate in peak_hours[:3]]
        
        insights = {
            "common_rejections": common_rejections[:5],  # Top 5
            "common_acceptances": common_acceptances[:5],
            "preferred_source": preferred_source,
            "peak_performance_hours": peak_performance_hours,
            "insights_count": len(events)
        }
        
        logger.info(
            f"Patterns extracted for user {user_id}: "
            f"{len(common_acceptances)} acceptance patterns, "
            f"preferred source: {preferred_source}"
        )
        
        return insights
    
    def _extract_common_patterns(self, texts: List[str]) -> List[str]:
        """
        Extract common patterns from list of texts.
        Returns common words/phrases.
        """
        if not texts:
            return []
        
        # Count word frequencies
        word_counter = Counter()
        
        for text in texts:
            # Simple word extraction
            words = text.lower().split()
            # Filter short words
            words = [w for w in words if len(w) > 2]
            word_counter.update(words)
        
        # Return most common
        return [word for word, count in word_counter.most_common(10)]
    
    async def get_training_data(
        self,
        user_id: str,
        days: int = 30
    ) -> List[str]:
        """
        Get accepted suggestions for N-gram training.
        
        Returns:
            List of accepted suggestion texts
        """
        user_oid = ObjectId(user_id)
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Get accepted suggestions
        cursor = self.feedback_collection.find({
            "user_id": user_oid,
            "action": "accepted",
            "timestamp": {"$gte": cutoff}
        })
        
        events = await cursor.to_list(length=500)
        
        # Extract texts
        texts = []
        for event in events:
            context = event.get("context_before", "")
            suggestion = event.get("suggestion_text", "")
            
            # Combine context + suggestion for training
            if context and suggestion:
                combined = f"{context} {suggestion}"
                texts.append(combined)
        
        logger.debug(f"Extracted {len(texts)} training samples for user {user_id}")
        
        return texts
