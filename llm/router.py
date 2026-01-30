"""
LLM router with automatic fallback.
"""
from typing import AsyncIterator, Optional
from loguru import logger

from config import get_settings
from .openrouter_client import OpenRouterClient
from .ollama_client import OllamaClient

settings = get_settings()


class LLMRouter:
    """Route LLM requests with automatic fallback."""
    
    def __init__(self):
        self.openrouter = OpenRouterClient() if settings.USE_CLOUD_LLM else None
        self.ollama = OllamaClient() if settings.USE_LOCAL_LLM_FALLBACK else None
        
        self.fallback_enabled = settings.LLM_FALLBACK_ENABLED
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7,
        stream: bool = True
    ) -> AsyncIterator[str]:
        """
        Generate with automatic fallback.
        
        Priority:
        1. OpenRouter (Gemini Flash 1.5)
        2. Ollama (phi3:mini)
        3. Raise error
        """
        errors = []
        
        # Try OpenRouter first
        if self.openrouter and settings.USE_CLOUD_LLM:
            try:
                logger.debug("Trying OpenRouter...")
                async for chunk in self.openrouter.generate(
                    prompt, max_tokens, temperature, stream
                ):
                    yield chunk
                
                logger.debug("✅ OpenRouter succeeded")
                return  # Success
            
            except Exception as e:
                error_msg = f"OpenRouter failed: {str(e)}"
                logger.warning(error_msg)
                errors.append(error_msg)
        
        # Fallback to Ollama
        if self.fallback_enabled and self.ollama:
            try:
                # Check if Ollama is available
                is_available = await self.ollama.is_available()
                
                if not is_available:
                    raise Exception("Ollama not running")
                
                logger.info("⚠️ Falling back to Ollama...")
                
                async for chunk in self.ollama.generate(
                    prompt, max_tokens, temperature, stream
                ):
                    yield chunk
                
                logger.info("✅ Ollama succeeded")
                return  # Success
            
            except Exception as e:
                error_msg = f"Ollama failed: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        # All options failed
        error_summary = "; ".join(errors)
        raise Exception(f"All LLM providers failed: {error_summary}")
    
    async def generate_non_streaming(
        self,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7
    ) -> str:
        """
        Generate without streaming.
        Returns complete text.
        """
        result = ""
        async for chunk in self.generate(prompt, max_tokens, temperature, stream=False):
            result += chunk
        return result
    
    async def health_check(self) -> dict:
        """
        Check health of LLM providers.
        """
        status = {
            "openrouter": {
                "enabled": settings.USE_CLOUD_LLM,
                "available": False,
                "model": settings.OPENROUTER_MODEL if self.openrouter else None
            },
            "ollama": {
                "enabled": settings.USE_LOCAL_LLM_FALLBACK,
                "available": False,
                "model": settings.OLLAMA_MODEL if self.ollama else None
            }
        }
        
        # Check OpenRouter (can't easily test without API call)
        if self.openrouter and settings.USE_CLOUD_LLM:
            status["openrouter"]["available"] = bool(self.openrouter.api_key)
        
        # Check Ollama
        if self.ollama:
            try:
                status["ollama"]["available"] = await self.ollama.is_available()
            except:
                pass
        
        return status
