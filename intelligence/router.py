"""
Intelligence API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger
from typing import List, Optional

from .schemas import (
    IntelligenceAnalysisResponse,
    AnalyzeContextRequest,
    MoodResponse,
    ClipboardItem,
    WorkflowResponse
)
from .service import IntelligenceService
from auth.router import get_current_user_data


router = APIRouter(prefix="/intelligence", tags=["Intelligence"])


def get_intelligence_service() -> IntelligenceService:
    """Get intelligence service instance."""
    return IntelligenceService()


@router.post("/analyze", response_model=IntelligenceAnalysisResponse)
async def analyze_context(
    request: AnalyzeContextRequest,
    user_data: tuple = Depends(get_current_user_data),
    intelligence_service: IntelligenceService = Depends(get_intelligence_service)
):
    """
    Analyze user context with intelligence modules.
    
    - Mood estimation from behavioral signals
    - Clipboard relevance scoring
    - Workflow detection
    
    Returns all insights in one call.
    """
    user_id, _ = user_data
    
    try:
        results = await intelligence_service.analyze_context(
            user_id=user_id,
            device_id=request.device_id,
            current_text=request.current_text
        )
        
        # Convert to response schema
        response = IntelligenceAnalysisResponse(
            mood=MoodResponse(**results["mood"]) if results.get("mood") else None,
            clipboard_relevance=[
                ClipboardItem(**item)
                for item in results.get("clipboard_relevance", [])
            ],
            workflow=WorkflowResponse(**results["workflow"]) if results.get("workflow") else None,
            analysis_time_ms=results["analysis_time_ms"]
        )
        
        logger.info(
            f"Intelligence analysis: user={user_id}, "
            f"mood={response.mood.current_mood if response.mood else None}, "
            f"time={response.analysis_time_ms}ms"
        )
        
        return response
    
    except Exception as e:
        logger.error(f"Intelligence analysis error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze context: {str(e)}"
        )


@router.get("/mood", response_model=MoodResponse)
async def get_mood(
    device_id: str,
    user_data: tuple = Depends(get_current_user_data),
    intelligence_service: IntelligenceService = Depends(get_intelligence_service)
):
    """
    Get current mood estimation only.
    Faster than full analysis.
    """
    user_id, _ = user_data
    
    try:
        results = await intelligence_service.analyze_context(
            user_id=user_id,
            device_id=device_id
        )
        
        if not results.get("mood"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No mood data available"
            )
        
        return MoodResponse(**results["mood"])
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Mood retrieval error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/clipboard", response_model=List[ClipboardItem])
async def get_clipboard_relevance(
    device_id: str,
    current_text: str = "",
    user_data: tuple = Depends(get_current_user_data),
    intelligence_service: IntelligenceService = Depends(get_intelligence_service)
):
    """
    Get clipboard items ranked by relevance.
    """
    user_id, _ = user_data
    
    try:
        results = await intelligence_service.analyze_context(
            user_id=user_id,
            device_id=device_id,
            current_text=current_text
        )
        
        return [
            ClipboardItem(**item)
            for item in results.get("clipboard_relevance", [])
        ]
    
    except Exception as e:
        logger.error(f"Clipboard relevance error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/workflow", response_model=Optional[WorkflowResponse])
async def get_workflow(
    device_id: str,
    user_data: tuple = Depends(get_current_user_data),
    intelligence_service: IntelligenceService = Depends(get_intelligence_service)
):
    """
    Get detected workflow.
    
    Returns None if no workflow detected.
    """
    user_id, _ = user_data
    
    try:
        results = await intelligence_service.analyze_context(
            user_id=user_id,
            device_id=device_id
        )
        
        if results.get("workflow"):
            return WorkflowResponse(**results["workflow"])
        else:
            return None
    
    except Exception as e:
        logger.error(f"Workflow detection error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
