"""
LLM service - business logic.
"""
from typing import List, Optional, Dict, Any
import time
from loguru import logger

from .router import LLMRouter
from .prompt_builder import PromptBuilder
from .schemas import Suggestion, SuggestionResponse
from stm import STMManager


class LLMService:
    """LLM service for suggestion generation."""
    
    def __init__(self):
        self.router = LLMRouter()
        self.stm_manager = STMManager()
    
    async def generate_suggestions(
        self,
        user_id: str,
        text_before: str,
        text_after: str = "",
        max_suggestions: int = 3,
        use_stm: bool = True,
        device_id: Optional[str] = None
    ) -> SuggestionResponse:
        """
        Generate text suggestions.
        
        Returns:
            SuggestionResponse with suggestions, source, and latency
        """
        start_time = time.time()
        
        # Get STM context if requested
        stm_context = None
        if use_stm:
            try:
                stm_response = await self.stm_manager.get_stm(user_id, device_id)
                if stm_response:
                    stm_data = stm_response.stm.dict()
                    from .context_compressor import ContextCompressor
                    stm_context = ContextCompressor.compress_stm_context(
                        stm_data,
                        max_tokens=1000
                    )
            except Exception as e:
                logger.warning(f"Failed to get STM: {e}")
        
        # Build prompt
        prompt = PromptBuilder.build_suggestion_prompt(
            text_before=text_before,
            text_after=text_after,
            stm_context=stm_context,
            max_suggestions=max_suggestions
        )
        
        # Generate with LLM
        try:
            result_text = await self.router.generate_non_streaming(
                prompt=prompt,
                max_tokens=50,
                temperature=0.7
            )
            
            # Parse suggestions (one per line)
            lines = [line.strip() for line in result_text.strip().split('\n') if line.strip()]
            
            suggestions = []
            for i, line in enumerate(lines[:max_suggestions]):
                # Clean up line (remove numbers, bullets, etc.)
                cleaned = line.lstrip('0123456789.-) ')
                
                if cleaned:
                    suggestions.append(Suggestion(
                        text=cleaned,
                        confidence=0.9 - (i * 0.1)  # Decrease confidence for later suggestions
                    ))
            
            # If no suggestions, add a default
            if not suggestions:
                suggestions.append(Suggestion(
                    text=text_before.split()[-1] if text_before else "the",
                    confidence=0.5
                ))
            
            source = "openrouter"  # TODO: track actual source from router
            
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            
            # Fallback: simple word-based suggestion
            words = text_before.split()
            if words:
                last_word = words[-1]
                suggestions = [
                    Suggestion(text=f"{last_word} ", confidence=0.3)
                ]
            else:
                suggestions = [
                    Suggestion(text="I ", confidence=0.3)
                ]
            
            source = "fallback"
        
        # Calculate latency
        latency_ms = int((time.time() - start_time) * 1000)
        
        return SuggestionResponse(
            suggestions=suggestions,
            source=source,
            latency_ms=latency_ms
        )
    
    async def health_check(self) -> Dict[str, Any]:
        """Check LLM provider health."""
        return await self.router.health_check()
