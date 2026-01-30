"""
OpenRouter API client for free flash models.
"""
import httpx
import asyncio
from typing import Optional, Dict, Any, AsyncIterator
from loguru import logger
import json

from config import get_settings

settings = get_settings()


class OpenRouterClient:
    """Client for OpenRouter API."""
    
    def __init__(self):
        self.api_key = settings.OPENROUTER_API_KEY
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = settings.OPENROUTER_MODEL
        self.timeout = settings.OPENROUTER_TIMEOUT_SECONDS
        self.max_retries = settings.OPENROUTER_MAX_RETRIES
        
        if not self.api_key:
            logger.warning("⚠️ OpenRouter API key not set. Cloud LLM disabled.")
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7,
        stream: bool = True
    ) -> AsyncIterator[str]:
        """
        Generate completion with streaming.
        Yields chunks of text.
        """
        if not self.api_key:
            raise ValueError("OpenRouter API key not configured")
        
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://aikey.app",  # Optional
            "X-Title": "AI Keyboard"  # Optional
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream
        }
        
        retry_count = 0
        last_error = None
        
        while retry_count < self.max_retries:
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    if stream:
                        # Streaming response
                        async with client.stream("POST", url, headers=headers, json=payload) as response:
                            if response.status_code == 429:
                                # Rate limit - retry with backoff
                                wait_time = 2 ** retry_count
                                logger.warning(f"OpenRouter rate limit. Retry in {wait_time}s...")
                                await asyncio.sleep(wait_time)
                                retry_count += 1
                                continue
                            
                            if response.status_code != 200:
                                error_text = await response.aread()
                                raise Exception(f"OpenRouter error {response.status_code}: {error_text.decode()}")
                            
                            # Parse SSE stream
                            async for line in response.aiter_lines():
                                if line.startswith("data: "):
                                    data_str = line[6:]  # Remove "data: " prefix
                                    
                                    if data_str == "[DONE]":
                                        break
                                    
                                    try:
                                        data = json.loads(data_str)
                                        delta = data.get("choices", [{}])[0].get("delta", {})
                                        content = delta.get("content", "")
                                        
                                        if content:
                                            yield content
                                    
                                    except json.JSONDecodeError:
                                        continue
                            
                            return  # Success
                    
                    else:
                        # Non-streaming response
                        response = await client.post(url, headers=headers, json=payload)
                        
                        if response.status_code == 429:
                            wait_time = 2 ** retry_count
                            logger.warning(f"OpenRouter rate limit. Retry in {wait_time}s...")
                            await asyncio.sleep(wait_time)
                            retry_count += 1
                            continue
                        
                        if response.status_code != 200:
                            raise Exception(f"OpenRouter error {response.status_code}: {response.text}")
                        
                        result = response.json()
                        content = result["choices"][0]["message"]["content"]
                        yield content
                        return
            
            except httpx.TimeoutException:
                last_error = "OpenRouter timeout"
                retry_count += 1
                logger.warning(f"OpenRouter timeout. Retry {retry_count}/{self.max_retries}")
                await asyncio.sleep(1)
            
            except Exception as e:
                last_error = str(e)
                retry_count += 1
                logger.error(f"OpenRouter error: {e}")
                
                if retry_count < self.max_retries:
                    await asyncio.sleep(1)
        
        # All retries failed
        raise Exception(f"OpenRouter failed after {self.max_retries} retries: {last_error}")
    
    async def generate_non_streaming(
        self,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7
    ) -> str:
        """
        Generate completion without streaming.
        Returns complete text.
        """
        result = ""
        async for chunk in self.generate(prompt, max_tokens, temperature, stream=False):
            result += chunk
        return result
