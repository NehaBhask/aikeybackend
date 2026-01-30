"""
Analytics API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional, List
from loguru import logger

from .schemas import (
    EndpointStatsResponse,
    TopEndpointResponse,
    UserActivityResponse,
    HourlyBreakdownResponse,
    SystemOverviewResponse,
    MetricEventResponse
)
from .collector import MetricsCollector
from .monitor import PerformanceMonitor
from auth.router import get_current_user_data


router = APIRouter(prefix="/analytics", tags=["Analytics"])


def get_metrics_collector() -> MetricsCollector:
    """Get metrics collector instance."""
    return MetricsCollector()


def get_performance_monitor() -> PerformanceMonitor:
    """Get performance monitor instance."""
    return PerformanceMonitor()


@router.get("/overview", response_model=SystemOverviewResponse)
async def get_system_overview(
    hours: int = 24,
    user_data: tuple = Depends(get_current_user_data),
    collector: MetricsCollector = Depends(get_metrics_collector),
    monitor: PerformanceMonitor = Depends(get_performance_monitor)
):
    """
    Get system-wide analytics overview.
    
    - Total requests
    - Average latency
    - Error rate
    - Unique users
    - Top endpoints
    """
    try:
        # Get overall stats
        stats = await monitor.get_endpoint_stats(hours=hours)
        
        # Get top endpoints
        top_endpoints = await monitor.get_top_endpoints(hours=hours, limit=5)
        
        # Count unique users
        unique_users = 0  # Would need separate query
        
        return SystemOverviewResponse(
            total_requests_24h=stats["total_requests"],
            avg_latency_ms=stats["avg_latency_ms"],
            error_rate=stats["error_rate"],
            unique_users_24h=unique_users,
            top_endpoints=[TopEndpointResponse(**ep) for ep in top_endpoints]
        )
    
    except Exception as e:
        logger.error(f"Failed to get analytics overview: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/endpoint/{endpoint:path}", response_model=EndpointStatsResponse)
async def get_endpoint_stats(
    endpoint: str,
    hours: int = 24,
    user_data: tuple = Depends(get_current_user_data),
    monitor: PerformanceMonitor = Depends(get_performance_monitor)
):
    """
    Get statistics for a specific endpoint.
    
    - Request count
    - Latency (avg, p95)
    - Error rate
    - RPS
    """
    try:
        # Add leading slash if missing
        if not endpoint.startswith("/"):
            endpoint = f"/{endpoint}"
        
        stats = await monitor.get_endpoint_stats(endpoint=endpoint, hours=hours)
        
        return EndpointStatsResponse(**stats)
    
    except Exception as e:
        logger.error(f"Failed to get endpoint stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/top-endpoints", response_model=List[TopEndpointResponse])
async def get_top_endpoints(
    hours: int = 24,
    limit: int = 10,
    user_data: tuple = Depends(get_current_user_data),
    monitor: PerformanceMonitor = Depends(get_performance_monitor)
):
    """
    Get top endpoints by request count.
    """
    try:
        top = await monitor.get_top_endpoints(hours=hours, limit=limit)
        
        return [TopEndpointResponse(**ep) for ep in top]
    
    except Exception as e:
        logger.error(f"Failed to get top endpoints: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/user-activity", response_model=UserActivityResponse)
async def get_user_activity(
    hours: int = 24,
    user_data: tuple = Depends(get_current_user_data),
    monitor: PerformanceMonitor = Depends(get_performance_monitor)
):
    """
    Get activity stats for current user.
    
    - Total requests
    - Endpoints used
    - Average latency
    """
    user_id, _ = user_data
    
    try:
        activity = await monitor.get_user_activity(user_id=user_id, hours=hours)
        
        return UserActivityResponse(**activity)
    
    except Exception as e:
        logger.error(f"Failed to get user activity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/hourly", response_model=List[HourlyBreakdownResponse])
async def get_hourly_breakdown(
    endpoint: Optional[str] = None,
    hours: int = 24,
    user_data: tuple = Depends(get_current_user_data),
    monitor: PerformanceMonitor = Depends(get_performance_monitor)
):
    """
    Get hourly request breakdown.
    
    - Visualize traffic patterns
    - Identify peak hours
    """
    try:
        breakdown = await monitor.get_hourly_breakdown(
            endpoint=endpoint,
            hours=hours
        )
        
        return [HourlyBreakdownResponse(**h) for h in breakdown]
    
    except Exception as e:
        logger.error(f"Failed to get hourly breakdown: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/events", response_model=List[MetricEventResponse])
async def get_recent_events(
    endpoint: Optional[str] = None,
    hours: int = 1,
    limit: int = 100,
    user_data: tuple = Depends(get_current_user_data),
    collector: MetricsCollector = Depends(get_metrics_collector)
):
    """
    Get recent metric events.
    
    - Raw event log
    - For debugging and detailed analysis
    """
    try:
        events = await collector.get_metrics(
            endpoint=endpoint,
            hours=hours,
            limit=limit
        )
        
        return [
            MetricEventResponse(
                timestamp=e["timestamp"].isoformat(),
                endpoint=e["endpoint"],
                method=e["method"],
                status_code=e["status_code"],
                latency_ms=e["latency_ms"],
                user_id=e.get("user_id")
            )
            for e in events
        ]
    
    except Exception as e:
        logger.error(f"Failed to get events: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/health")
async def analytics_health():
    """
    Analytics service health check.
    """
    return {
        "status": "healthy",
        "service": "analytics"
    }
