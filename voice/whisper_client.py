"""
OpenAI Whisper API client for transcription.
"""
import httpx
from typing import Optional, Dict
from loguru import logger
import os

from config import get_settings

settings = get_settings()


class WhisperClient:
    """Client for OpenAI Whisper API."""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.base_url = "https://api.openai.com/v1"
        self.model = settings.WHISPER_MODEL or "whisper-1"
        self.timeout = settings.WHISPER_TIMEOUT_SECONDS or 30
        
        if not self.api_key:
            logger.warning("⚠️ OpenAI API key not set. Whisper transcription disabled.")
    
    async def transcribe(
        self,
        audio_file_path: str,
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        temperature: float = 0.0
    ) -> Dict:
        """
        Transcribe audio file using Whisper API.
        
        Args:
            audio_file_path: Path to audio file
            language: ISO-639-1 language code (optional)
            prompt: Context prompt for better accuracy (optional)
            temperature: Sampling temperature 0-1 (0 = deterministic)
        
        Returns:
            {
                "text": str,
                "language": str,
                "duration": float,
                "segments": [...] (optional)
            }
        
        Raises:
            Exception: If API call fails
        """
        if not self.api_key:
            raise ValueError("OpenAI API key not configured")
        
        if not os.path.exists(audio_file_path):
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")
        
        url = f"{self.base_url}/audio/transcriptions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        
        # Prepare multipart form data
        files = {
            "file": open(audio_file_path, "rb")
        }
        
        data = {
            "model": self.model,
            "response_format": "verbose_json",  # Get detailed response
            "temperature": temperature
        }
        
        if language:
            data["language"] = language
        
        if prompt:
            data["prompt"] = prompt
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    files=files,
                    data=data
                )
                
                # Close file
                files["file"].close()
                
                if response.status_code == 200:
                    result = response.json()
                    
                    logger.info(
                        f"Whisper transcription: {len(result.get('text', ''))} chars, "
                        f"language: {result.get('language', 'unknown')}"
                    )
                    
                    return result
                
                elif response.status_code == 429:
                    raise Exception("Whisper API rate limit exceeded. Try again later.")
                
                else:
                    error_msg = response.text
                    logger.error(f"Whisper API error {response.status_code}: {error_msg}")
                    raise Exception(f"Whisper API error: {error_msg}")
        
        except httpx.TimeoutException:
            raise Exception("Whisper API timeout")
        
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            raise
        
        finally:
            # Ensure file is closed
            if not files["file"].closed:
                files["file"].close()
    
    async def detect_language(
        self,
        audio_file_path: str
    ) -> str:
        """
        Detect language from audio file.
        Uses Whisper's language detection.
        
        Returns:
            ISO-639-1 language code (e.g., "en", "es")
        """
        # Transcribe with no language specified
        result = await self.transcribe(audio_file_path)
        return result.get("language", "unknown")
