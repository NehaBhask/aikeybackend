"""
LLM/Suggestion API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from typing import AsyncIterator
from loguru import logger

from .schemas import (
    SuggestionRequest,
    SuggestionResponse,
    CompletionRequest,
    LLMHealthResponse
)
from .service import LLMService
from .router import LLMRouter
from auth.router import get_current_user_data


router = APIRouter(prefix="/suggestions", tags=["Suggestions"])


# Dependency: Get LLM service
def get_llm_service() -> LLMService:
    """Get LLM service instance."""
    return LLMService()


@router.post("/generate", response_model=SuggestionResponse)
async def generate_suggestions(
    request: SuggestionRequest,
    user_data: tuple = Depends(get_current_user_data),
    llm_service: LLMService = Depends(get_llm_service)
):
    """
    Generate text suggestions.
    
    - Uses LLM (OpenRouter or Ollama)
    - Optionally uses STM context
    - Returns 1-5 suggestions
    - Tracks latency
    """
    user_id, _ = user_data
    
    try:
        response = await llm_service.generate_suggestions(
            user_id=user_id,
            text_before=request.text_before,
            text_after=request.text_after or "",
            max_suggestions=request.max_suggestions,
            use_stm=request.use_stm,
            device_id=request.device_id
        )
        
        logger.info(
            f"Suggestions generated: user={user_id}, "
            f"count={len(response.suggestions)}, "
            f"source={response.source}, "
            f"latency={response.latency_ms}ms"
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Suggestion generation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate suggestions: {str(e)}"
        )


@router.post("/complete")
async def complete_text(
    request: CompletionRequest,
    user_data: tuple = Depends(get_current_user_data)
):
    """
    General text completion.
    
    - Supports streaming
    - No STM context
    - Raw LLM output
    """
    try:
        llm_router = LLMRouter()
        
        if request.stream:
            # Streaming response
            async def generate_stream() -> AsyncIterator[str]:
                try:
                    async for chunk in llm_router.generate(
                        prompt=request.prompt,
                        max_tokens=request.max_tokens,
                        temperature=request.temperature,
                        stream=True
                    ):
                        yield chunk
                except Exception as e:
                    logger.error(f"Stream error: {e}")
                    yield f"\n\n[Error: {str(e)}]"
            
            return StreamingResponse(
                generate_stream(),
                media_type="text/plain"
            )
        
        else:
            # Non-streaming
            result = await llm_router.generate_non_streaming(
                prompt=request.prompt,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )
            
            return {"completion": result}
    
    except Exception as e:
        logger.error(f"Completion error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to complete text: {str(e)}"
        )


@router.get("/health", response_model=LLMHealthResponse)
async def llm_health_check(
    llm_service: LLMService = Depends(get_llm_service)
):
    """
    Check LLM provider health.
    
    - Shows availability of OpenRouter and Ollama
    - Model information
    """
    try:
        status = await llm_service.health_check()
        return LLMHealthResponse(**status)
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
