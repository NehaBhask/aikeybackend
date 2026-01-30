"""
N-gram API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from typing import List
from loguru import logger

from .schemas import (
    NGramResponse,
    NGramSuggestion,
    HybridResponse,
    HybridSuggestion,
    TrainRequest,
    NGramStatsResponse
)
from .service import get_ngram_service, NGramService
from .parallel import ParallelExecutor
from auth.router import get_current_user_data
from llm import LLMService


router = APIRouter(prefix="/ngram", tags=["N-gram"])


@router.get("/suggest", response_model=NGramResponse)
async def ngram_suggest(
    text_before: str,
    max_suggestions: int = 3,
    user_data: tuple = Depends(get_current_user_data),
    ngram_service: NGramService = Depends(get_ngram_service)
):
    """
    Get N-gram suggestions (fast, local).
    
    - Target latency: <10ms
    - Based on last 2 words
    - No LLM call
    """
    try:
        suggestions, latency = ngram_service.get_suggestions(
            text_before=text_before,
            max_suggestions=max_suggestions
        )
        
        # Convert to schema
        suggestion_objs = [
            NGramSuggestion(text=word, confidence=prob)
            for word, prob in suggestions
        ]
        
        return NGramResponse(
            suggestions=suggestion_objs,
            latency_ms=latency,
            source="ngram"
        )
    
    except Exception as e:
        logger.error(f"N-gram suggestion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/hybrid", response_model=HybridResponse)
async def hybrid_suggest(
    text_before: str,
    text_after: str = "",
    max_suggestions: int = 5,
    use_stm: bool = True,
    device_id: str = None,
    wait_for_both: bool = False,
    user_data: tuple = Depends(get_current_user_data),
    ngram_service: NGramService = Depends(get_ngram_service)
):
    """
    Get hybrid suggestions (N-gram + LLM in parallel).
    
    - Runs both N-gram and LLM simultaneously
    - Returns first available OR both (if wait_for_both=True)
    - Merges results, prioritizing N-gram
    - De-duplicates suggestions
    """
    user_id, _ = user_data
    
    try:
        # Define async functions for parallel execution
        async def ngram_func():
            suggestions, latency = ngram_service.get_suggestions(
                text_before=text_before,
                max_suggestions=max_suggestions
            )
            return {
                "suggestions": [
                    {"text": word, "confidence": prob}
                    for word, prob in suggestions
                ],
                "latency_ms": latency
            }
        
        async def llm_func():
            llm_service = LLMService()
            response = await llm_service.generate_suggestions(
                user_id=user_id,
                text_before=text_before,
                text_after=text_after,
                max_suggestions=max_suggestions,
                use_stm=use_stm,
                device_id=device_id
            )
            return {
                "suggestions": [
                    {"text": sug.text, "confidence": sug.confidence}
                    for sug in response.suggestions
                ],
                "latency_ms": response.latency_ms
            }
        
        # Execute in parallel
        results = await ParallelExecutor.execute_parallel(
            ngram_func=ngram_func,
            llm_func=llm_func,
            timeout_seconds=3.0,
            wait_for_both=wait_for_both
        )
        
        # Extract suggestions
        ngram_suggestions = []
        llm_suggestions = []
        
        if results["ngram"]:
            ngram_suggestions = results["ngram"]["suggestions"]
        
        if results["llm"]:
            llm_suggestions = results["llm"]["suggestions"]
        
        # Merge
        merged = ParallelExecutor.merge_suggestions(
            ngram_suggestions=ngram_suggestions,
            llm_suggestions=llm_suggestions,
            max_total=max_suggestions
        )
        
        # Convert to schema
        hybrid_suggestions = [
            HybridSuggestion(**sug)
            for sug in merged
        ]
        
        # Determine sources used
        sources_used = []
        if results["ngram"]:
            sources_used.append("ngram")
        if results["llm"]:
            sources_used.append("llm")
        
        return HybridResponse(
            suggestions=hybrid_suggestions,
            ngram_latency_ms=results["ngram"]["latency_ms"] if results["ngram"] else None,
            llm_latency_ms=results["llm"]["latency_ms"] if results["llm"] else None,
            total_latency_ms=results["total_latency_ms"],
            first_responder=results["first_responder"],
            sources_used=sources_used
        )
    
    except Exception as e:
        logger.error(f"Hybrid suggestion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/train")
async def train_model(
    request: TrainRequest,
    background_tasks: BackgroundTasks,
    user_data: tuple = Depends(get_current_user_data),
    ngram_service: NGramService = Depends(get_ngram_service)
):
    """
    Train N-gram model from user text.
    
    - Incremental training
    - Runs in background
    - Saves model to disk
    """
    try:
        # Train in background
        background_tasks.add_task(
            ngram_service.train_from_text,
            request.text
        )
        
        # Save model in background
        background_tasks.add_task(
            ngram_service.save_model
        )
        
        return {
            "message": "Training scheduled",
            "text_length": len(request.text)
        }
    
    except Exception as e:
        logger.error(f"N-gram training error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/stats", response_model=NGramStatsResponse)
async def get_stats(
    user_data: tuple = Depends(get_current_user_data),
    ngram_service: NGramService = Depends(get_ngram_service)
):
    """
    Get N-gram model statistics.
    
    - Model size
    - Vocabulary size
    - Performance metrics
    """
    try:
        stats = ngram_service.get_stats()
        return NGramStatsResponse(**stats)
    
    except Exception as e:
        logger.error(f"N-gram stats error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/reset")
async def reset_model(
    user_data: tuple = Depends(get_current_user_data),
    ngram_service: NGramService = Depends(get_ngram_service)
):
    """
    Reset N-gram model to default.
    
    - Clears learned patterns
    - Restores default English corpus
    """
    try:
        ngram_service.reset_model()
        
        return {
            "message": "N-gram model reset to default"
        }
    
    except Exception as e:
        logger.error(f"N-gram reset error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
