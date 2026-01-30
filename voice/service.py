"""
Voice input service.
"""
import os
import time
import hashlib
from typing import Optional, Dict
from pathlib import Path
from loguru import logger

from config import get_settings
from .whisper_client import WhisperClient
from .validator import AudioValidator

settings = get_settings()


class VoiceService:
    """Voice input service using Whisper."""
    
    def __init__(self):
        self.whisper_client = WhisperClient()
        self.temp_dir = Path(settings.UPLOAD_TEMP_DIR or "data/temp")
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Simple in-memory cache (for demo)
        # In production, use Redis
        self._cache = {}
    
    def _get_file_hash(self, file_path: str) -> str:
        """Calculate MD5 hash of file for caching."""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            # Read in chunks to handle large files
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    async def transcribe_audio(
        self,
        audio_file_path: str,
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        use_cache: bool = True
    ) -> Dict:
        """
        Transcribe audio file.
        
        Args:
            audio_file_path: Path to audio file
            language: Language hint (ISO-639-1)
            prompt: Context prompt
            use_cache: Use cached result if available
        
        Returns:
            {
                "text": str,
                "language": str,
                "duration_seconds": float,
                "confidence": float,
                "processing_time_ms": int,
                "from_cache": bool
            }
        """
        start_time = time.time()
        
        # Validate file
        is_valid, error = AudioValidator.validate_file(audio_file_path)
        if not is_valid:
            raise ValueError(f"Invalid audio file: {error}")
        
        # Check cache
        file_hash = None
        if use_cache:
            file_hash = self._get_file_hash(audio_file_path)
            
            if file_hash in self._cache:
                cached_result = self._cache[file_hash]
                cached_result["from_cache"] = True
                logger.info(f"Cache hit for audio file: {file_hash[:8]}...")
                return cached_result
        
        # Transcribe with Whisper
        try:
            result = await self.whisper_client.transcribe(
                audio_file_path=audio_file_path,
                language=language,
                prompt=prompt
            )
            
            # Calculate processing time
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            # Format response
            transcription = {
                "text": result.get("text", ""),
                "language": result.get("language", "unknown"),
                "duration_seconds": result.get("duration", 0.0),
                "confidence": self._estimate_confidence(result),
                "processing_time_ms": processing_time_ms,
                "from_cache": False
            }
            
            # Cache result
            if use_cache and file_hash:
                self._cache[file_hash] = transcription.copy()
                logger.debug(f"Cached transcription: {file_hash[:8]}...")
            
            return transcription
        
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise
    
    def _estimate_confidence(self, whisper_result: Dict) -> float:
        """
        Estimate confidence score from Whisper result.
        
        Whisper doesn't provide confidence directly,
        so we estimate from available metrics.
        """
        # Check if we have segments with probabilities
        if "segments" in whisper_result and whisper_result["segments"]:
            # Average probability across segments
            probs = [seg.get("avg_logprob", -1.0) for seg in whisper_result["segments"]]
            
            if probs:
                avg_logprob = sum(probs) / len(probs)
                # Convert log probability to confidence (rough estimate)
                # Log probs typically range from -1 to 0
                confidence = max(0.0, min(1.0, (avg_logprob + 1.0)))
                return round(confidence, 2)
        
        # Default: assume high confidence if transcription succeeded
        return 0.85
    
    async def save_upload(
        self,
        file_content: bytes,
        filename: str
    ) -> str:
        """
        Save uploaded audio file temporarily.
        
        Returns:
            Path to saved file
        """
        # Generate unique filename
        timestamp = int(time.time() * 1000)
        safe_filename = f"{timestamp}_{filename}"
        file_path = self.temp_dir / safe_filename
        
        # Write file
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        logger.debug(f"Saved upload: {file_path}")
        
        return str(file_path)
    
    def cleanup_temp_file(self, file_path: str):
        """Delete temporary file."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Deleted temp file: {file_path}")
        except Exception as e:
            logger.warning(f"Failed to delete temp file {file_path}: {e}")
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics."""
        return {
            "cached_files": len(self._cache),
            "cache_size_bytes": sum(
                len(v.get("text", "")) for v in self._cache.values()
            )
        }
