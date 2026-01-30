"""
Performance monitoring - aggregate metrics.
"""
from typing import Optional, Dict, List
from datetime import datetime, timedelta
from bson import ObjectId
from loguru import logger
import statistics

from config import Database


class PerformanceMonitor:
    """Monitor and aggregate performance metrics."""
    
    def __init__(self):
        self.db = Database.get_database()
        self.metrics_collection = self.db.analytics_metrics
    
    async def get_endpoint_stats(
        self,
        endpoint: Optional[str] = None,
        hours: int = 24
    ) -> Dict:
        """
        Get aggregated statistics for endpoint(s).
        
        Args:
            endpoint: Specific endpoint (None = all)
            hours: Time window
        
        Returns:
            {
                "total_requests": int,
                "avg_latency_ms": float,
                "p95_latency_ms": float,
                "error_rate": float,
                "requests_per_hour": float
            }
        """
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        match_stage = {"timestamp": {"$gte": cutoff}}
        if endpoint:
            match_stage["endpoint"] = endpoint
        
        # Aggregate using MongoDB pipeline
        pipeline = [
            {"$match": match_stage},
            {
                "$group": {
                    "_id": None,
                    "total": {"$sum": 1},
                    "avg_latency": {"$avg": "$latency_ms"},
                    "latencies": {"$push": "$latency_ms"},
                    "errors": {
                        "$sum": {
                            "$cond": [{"$gte": ["$status_code", 400]}, 1, 0]
                        }
                    }
                }
            }
        ]
        
        result = await self.metrics_collection.aggregate(pipeline).to_list(length=1)
        
        if not result:
            return {
                "total_requests": 0,
                "avg_latency_ms": 0.0,
                "p95_latency_ms": 0.0,
                "error_rate": 0.0,
                "requests_per_hour": 0.0
            }
        
        data = result[0]
        total = data.get("total", 0)
        latencies = data.get("latencies", [])
        errors = data.get("errors", 0)
        
        # Calculate percentiles
        p95 = 0.0
        if latencies:
            sorted_latencies = sorted(latencies)
            p95_index = int(len(sorted_latencies) * 0.95)
            p95 = sorted_latencies[p95_index] if p95_index < len(sorted_latencies) else sorted_latencies[-1]
        
        return {
            "total_requests": total,
            "avg_latency_ms": round(data.get("avg_latency", 0.0), 2),
            "p95_latency_ms": round(p95, 2),
            "error_rate": round(errors / total if total > 0 else 0.0, 4),
            "requests_per_hour": round(total / hours, 2)
        }
    
    async def get_top_endpoints(
        self,
        hours: int = 24,
        limit: int = 10
    ) -> List[Dict]:
        """
        Get top endpoints by request count.
        
        Returns:
            List of {endpoint, count, avg_latency}
        """
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        pipeline = [
            {"$match": {"timestamp": {"$gte": cutoff}}},
            {
                "$group": {
                    "_id": "$endpoint",
                    "count": {"$sum": 1},
                    "avg_latency": {"$avg": "$latency_ms"}
                }
            },
            {"$sort": {"count": -1}},
            {"$limit": limit}
        ]
        
        results = await self.metrics_collection.aggregate(pipeline).to_list(length=limit)
        
        return [
            {
                "endpoint": r["_id"],
                "count": r["count"],
                "avg_latency_ms": round(r["avg_latency"], 2)
            }
            for r in results
        ]
    
    async def get_user_activity(
        self,
        user_id: str,
        hours: int = 24
    ) -> Dict:
        """
        Get activity stats for a specific user.
        
        Returns:
            {
                "total_requests": int,
                "endpoints_used": List[str],
                "avg_latency_ms": float
            }
        """
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        user_oid = ObjectId(user_id)
        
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
                    "endpoints": {"$addToSet": "$endpoint"},
                    "avg_latency": {"$avg": "$latency_ms"}
                }
            }
        ]
        
        result = await self.metrics_collection.aggregate(pipeline).to_list(length=1)
        
        if not result:
            return {
                "total_requests": 0,
                "endpoints_used": [],
                "avg_latency_ms": 0.0
            }
        
        data = result[0]
        
        return {
            "total_requests": data.get("total", 0),
            "endpoints_used": data.get("endpoints", []),
            "avg_latency_ms": round(data.get("avg_latency", 0.0), 2)
        }
    
    async def get_hourly_breakdown(
        self,
        endpoint: Optional[str] = None,
        hours: int = 24
    ) -> List[Dict]:
        """
        Get hourly request breakdown.
        
        Returns:
            List of {hour, count}
        """
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        match_stage = {"timestamp": {"$gte": cutoff}}
        if endpoint:
            match_stage["endpoint"] = endpoint
        
        pipeline = [
            {"$match": match_stage},
            {
                "$group": {
                    "_id": {
                        "$dateToString": {
                            "format": "%Y-%m-%d %H:00",
                            "date": "$timestamp"
                        }
                    },
                    "count": {"$sum": 1}
                }
            },
            {"$sort": {"_id": 1}}
        ]
        
        results = await self.metrics_collection.aggregate(pipeline).to_list(length=hours)
        
        return [
            {
                "hour": r["_id"],
                "count": r["count"]
            }
            for r in results
        ]
