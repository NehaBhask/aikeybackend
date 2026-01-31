"""
Suggestion API router - HTTP endpoints for suggestions.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger
from typing import Optional

from suggestion.schemas import (
    SuggestionRequest,
    SuggestionResponse,
    HybridSuggestionRequest,
    HybridSuggestionResponse,
    Suggestion,
    SuggestionType,
    SuggestionSource,
)
from suggestion.engine import SuggestionEngine
from core.dependencies import get_current_user
from ngram.service import NGramService
from llm.service import LLMService
from stm.manager import STMManager

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


# Dependency: Get suggestion engine
def get_suggestion_engine() -> SuggestionEngine:
    """Get suggestion engine instance."""
    return SuggestionEngine(
        ngram_service=NGramService(),
        llm_service=LLMService(),
        stm_manager=STMManager()
    )


@router.post("/hybrid", response_model=HybridSuggestionResponse)
async def get_hybrid_suggestion(
    request: HybridSuggestionRequest,
    current_user: dict = Depends(get_current_user),
    engine: SuggestionEngine = Depends(get_suggestion_engine)
):
    """
    Get hybrid suggestion (N-gram + LLM).
    
    This is the main endpoint for getting AI-powered suggestions.
    It combines fast N-gram word completions with context-aware LLM completions.
    """
    try:
        # Validate user_id matches
        if request.user_id != current_user["user_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User ID mismatch"
            )
        
        # Get hybrid suggestion
        response = await engine.get_hybrid_suggestion(request)
        
        # Log metrics
        logger.info(
            f"Hybrid suggestion: user={request.user_id}, "
            f"latency={response.total_latency_ms}ms, "
            f"ngram_count={len(response.ngram_words)}, "
            f"llm_provided={response.llm_completion is not None}"
        )
        
        return response
    
    except Exception as e:
        logger.error(f"Hybrid suggestion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate suggestion: {str(e)}"
        )


@router.post("/ngram", response_model=SuggestionResponse)
async def get_ngram_only_suggestion(
    request: SuggestionRequest,
    current_user: dict = Depends(get_current_user),
    engine: SuggestionEngine = Depends(get_suggestion_engine)
):
    """
    Get N-gram-only suggestion (fast, \u003c10ms).
    
    Use this endpoint when you only need word completions without LLM.
    Ideal for fast autocomplete scenarios.
    """
    try:
        # Validate user_id
        if request.user_id != current_user["user_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User ID mismatch"
            )
        
        import time
        start_time = time.time()
        
        # Get N-gram suggestions only
        ngram_words = await engine._get_ngram_suggestions(
            text_before=request.text_before_cursor,
            user_id=request.user_id,
            max_suggestions=request.max_suggestions,
            threshold=0.30  # Lower threshold for N-gram only
        )
        
        # Convert to Suggestion objects
        suggestions = [
            Suggestion(
                text=word,
                type=SuggestionType.COMPLETION,
                source=SuggestionSource.NGRAM,
                confidence=0.6 - (i * 0.1),  # Decreasing confidence
                metadata={}
            )
            for i, word in enumerate(ngram_words)
        ]
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        return SuggestionResponse(
            suggestions=suggestions,
            latency_ms=latency_ms,
            session_id=request.user_id  # Use user_id as session placeholder
        )
    
    except Exception as e:
        logger.error(f"N-gram suggestion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate N-gram suggestion: {str(e)}"
        )


@router.post("/llm", response_model=SuggestionResponse)
async def get_llm_only_suggestion(
    request: SuggestionRequest,
    current_user: dict = Depends(get_current_user),
    engine: SuggestionEngine = Depends(get_suggestion_engine)
):
    """
    Get LLM-only suggestion (slower, ~150ms).
    
    Use this endpoint when you want high-quality context-aware completions
    without N-gram word suggestions.
    """
    try:
        # Validate user_id
        if request.user_id != current_user["user_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User ID mismatch"
            )
        
        import time
        start_time = time.time()
        
        # Get STM data
        stm_data = await engine.stm_manager.get_session(request.user_id)
        
        # Get LLM suggestion only
        llm_text, llm_confidence = await engine._get_llm_suggestion(
            text_before=request.text_before_cursor,
            text_after=request.text_after_cursor,
            user_id=request.user_id,
            app_context={
                "app_name": request.app_name,
                "document_type": request.document_type
            },
            stm_data=stm_data,
            threshold=0.50  # Moderate threshold for LLM only
        )
        
        suggestions = []
        if llm_text and llm_confidence:
            suggestions.append(Suggestion(
                text=llm_text,
                type=SuggestionType.COMPLETION,
                source=SuggestionSource.LLM,
                confidence=llm_confidence,
                metadata={}
            ))
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        return SuggestionResponse(
            suggestions=suggestions,
            latency_ms=latency_ms,
            session_id=request.user_id
        )
    
    except Exception as e:
        logger.error(f"LLM suggestion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate LLM suggestion: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """Health check for suggestion service."""
    return {
        "status": "healthy",
        "service": "suggestion",
        "endpoints": {
            "hybrid": "/suggestions/hybrid",
            "ngram": "/suggestions/ngram",
            "llm": "/suggestions/llm"
        }
    }
