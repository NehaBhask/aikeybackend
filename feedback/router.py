"""
Feedback API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from loguru import logger

from .schemas import (
    LogFeedbackRequest,
    FeedbackResponse,
    FeedbackStatsResponse,
    PatternInsightResponse
)
from .logger import FeedbackLogger
from .statistics import StatisticsAggregator
from .patterns import PatternExtractor
from .service import LearningService
from auth.router import get_current_user_data


router = APIRouter(prefix="/feedback", tags=["Feedback"])


def get_feedback_logger() -> FeedbackLogger:
    """Get feedback logger instance."""
    return FeedbackLogger()


def get_statistics_aggregator() -> StatisticsAggregator:
    """Get statistics aggregator instance."""
    return StatisticsAggregator()


def get_pattern_extractor() -> PatternExtractor:
    """Get pattern extractor instance."""
    return PatternExtractor()


def get_learning_service() -> LearningService:
    """Get learning service instance."""
    return LearningService()


@router.post("/log", response_model=FeedbackResponse)
async def log_feedback(
    request: LogFeedbackRequest,
    background_tasks: BackgroundTasks,
    user_data: tuple = Depends(get_current_user_data),
    feedback_logger: FeedbackLogger = Depends(get_feedback_logger),
    statistics: StatisticsAggregator = Depends(get_statistics_aggregator)
):
    """
    Log user feedback on a suggestion.
    
    - Records accept/reject/ignore/edit action
    - Updates statistics in background
    - Triggers learning if needed
    """
    user_id, _ = user_data
    
    try:
        # Log feedback
        feedback_id = await feedback_logger.log_feedback(
            user_id=user_id,
            device_id=request.device_id,
            suggestion_id=request.suggestion_id,
            action=request.action,
            suggestion_text=request.suggestion_text,
            suggestion_source=request.suggestion_source,
            context_before=request.context_before,
            context_after=request.context_after or "",
            user_edit=request.user_edit,
            latency_ms=request.latency_ms,
            metadata=request.metadata or {}
        )
        
        # Update stats in background
        background_tasks.add_task(
            statistics.update_user_stats,
            user_id,
            30
        )
        
        logger.info(
            f"Feedback logged: user={user_id}, action={request.action}, "
            f"id={feedback_id}"
        )
        
        return FeedbackResponse(
            message="Feedback logged successfully",
            feedback_id=feedback_id
        )
    
    except Exception as e:
        logger.error(f"Failed to log feedback: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/stats", response_model=FeedbackStatsResponse)
async def get_stats(
    user_data: tuple = Depends(get_current_user_data),
    statistics: StatisticsAggregator = Depends(get_statistics_aggregator)
):
    """
    Get feedback statistics for current user.
    
    - Total suggestions delivered
    - Acceptance/rejection rates
    - Source preference
    - Average latency
    """
    user_id, _ = user_data
    
    try:
        stats = await statistics.get_or_update_stats(user_id, days=30)
        
        if not stats:
            # No feedback yet
            return FeedbackStatsResponse(
                total_suggestions=0,
                accepted_count=0,
                rejected_count=0,
                ignored_count=0,
                edited_count=0,
                acceptance_rate=0.0,
                source_preference={
                    "ngram": 0,
                    "llm": 0,
                    "hybrid": 0
                },
                avg_latency_ms=0.0,
                last_updated=None
            )
        
        return FeedbackStatsResponse(
            total_suggestions=stats.get("total_suggestions", 0),
            accepted_count=stats.get("accepted_count", 0),
            rejected_count=stats.get("rejected_count", 0),
            ignored_count=stats.get("ignored_count", 0),
            edited_count=stats.get("edited_count", 0),
            acceptance_rate=stats.get("acceptance_rate", 0.0),
            source_preference={
                "ngram": stats.get("ngram_accepted", 0),
                "llm": stats.get("llm_accepted", 0),
                "hybrid": stats.get("hybrid_accepted", 0)
            },
            avg_latency_ms=stats.get("avg_latency_ms", 0.0),
            last_updated=stats.get("last_updated")
        )
    
    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/patterns", response_model=PatternInsightResponse)
async def get_patterns(
    user_data: tuple = Depends(get_current_user_data),
    pattern_extractor: PatternExtractor = Depends(get_pattern_extractor)
):
    """
    Get extracted patterns from user feedback.
    
    - Common rejections (what to avoid)
    - Common acceptances (what works)
    - Preferred suggestion source
    - Peak performance hours
    """
    user_id, _ = user_data
    
    try:
        patterns = await pattern_extractor.extract_patterns(user_id, days=30)
        
        return PatternInsightResponse(**patterns)
    
    except Exception as e:
        logger.error(f"Failed to extract patterns: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/learn")
async def trigger_learning(
    background_tasks: BackgroundTasks,
    user_data: tuple = Depends(get_current_user_data),
    learning_service: LearningService = Depends(get_learning_service)
):
    """
    Trigger learning process for current user.
    
    - Updates statistics
    - Extracts patterns
    - Trains N-gram model with accepted suggestions
    
    Runs in background.
    """
    user_id, _ = user_data
    
    try:
        # Run learning in background
        background_tasks.add_task(
            learning_service.process_user_learning,
            user_id,
            30
        )
        
        return {
            "message": "Learning process started",
            "user_id": user_id
        }
    
    except Exception as e:
        logger.error(f"Failed to trigger learning: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/history")
async def get_feedback_history(
    limit: int = 50,
    action: str = None,
    user_data: tuple = Depends(get_current_user_data),
    feedback_logger: FeedbackLogger = Depends(get_feedback_logger)
):
    """
    Get feedback history for current user.
    
    Optional filters:
    - action: accepted, rejected, ignored, edited
    - limit: max events to return (default 50)
    """
    user_id, _ = user_data
    
    try:
        events = await feedback_logger.get_user_feedback(
            user_id=user_id,
            limit=min(limit, 100),  # Cap at 100
            action=action,
            days=30
        )
        
        return {
            "count": len(events),
            "events": events
        }
    
    except Exception as e:
        logger.error(f"Failed to get feedback history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
