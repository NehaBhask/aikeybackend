"""
Ollama client for local LLM fallback.
"""
import httpx
from typing import AsyncIterator
from loguru import logger
import json

from config import get_settings

settings = get_settings()


class OllamaClient:
    """Client for local Ollama."""
    
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT_SECONDS
    
    async def is_available(self) -> bool:
        """Check if Ollama is running."""
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except:
            return False
    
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
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                if stream:
                    # Streaming response
                    async with client.stream("POST", url, json=payload) as response:
                        if response.status_code != 200:
                            error_text = await response.aread()
                            raise Exception(f"Ollama error {response.status_code}: {error_text.decode()}")
                        
                        async for line in response.aiter_lines():
                            if line:
                                try:
                                    data = json.loads(line)
                                    chunk = data.get("response", "")
                                    
                                    if chunk:
                                        yield chunk
                                    
                                    # Check if done
                                    if data.get("done", False):
                                        break
                                
                                except json.JSONDecodeError:
                                    continue
                
                else:
                    # Non-streaming
                    response = await client.post(url, json=payload)
                    
                    if response.status_code != 200:
                        raise Exception(f"Ollama error {response.status_code}: {response.text}")
                    
                    result = response.json()
                    yield result["response"]
        
        except httpx.TimeoutException:
            raise Exception("Ollama timeout")
        except httpx.ConnectError:
            raise Exception("Ollama not running")
        except Exception as e:
            raise Exception(f"Ollama error: {str(e)}")
    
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
