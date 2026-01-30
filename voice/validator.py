"""
Audio file validation.
"""
import os
from typing import Optional, Tuple
import magic  # python-magic for file type detection
from loguru import logger


class AudioValidator:
    """Validate audio files for transcription."""
    
    # Supported MIME types
    SUPPORTED_FORMATS = {
        "audio/wav",
        "audio/x-wav",
        "audio/mpeg",
        "audio/mp3",
        "audio/mp4",
        "audio/m4a",
        "audio/x-m4a",
        "audio/webm",
        "audio/flac",
        "audio/ogg"
    }
    
    # Supported extensions
    SUPPORTED_EXTENSIONS = {
        ".wav",
        ".mp3",
        ".m4a",
        ".webm",
        ".flac",
        ".ogg"
    }
    
    # Max file size (25MB - Whisper API limit)
    MAX_FILE_SIZE = 25 * 1024 * 1024  # 25MB in bytes
    
    @staticmethod
    def validate_file(
        file_path: str,
        max_size: Optional[int] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate audio file.
        
        Args:
            file_path: Path to audio file
            max_size: Optional custom max size (bytes)
        
        Returns:
            (is_valid, error_message)
        """
        max_size = max_size or AudioValidator.MAX_FILE_SIZE
        
        # Check file exists
        if not os.path.exists(file_path):
            return (False, "File not found")
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            return (False, "File is empty")
        
        if file_size > max_size:
            size_mb = file_size / (1024 * 1024)
            max_mb = max_size / (1024 * 1024)
            return (False, f"File too large: {size_mb:.1f}MB (max {max_mb:.1f}MB)")
        
        # Check file extension
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext not in AudioValidator.SUPPORTED_EXTENSIONS:
            return (False, f"Unsupported file extension: {ext}")
        
        # Check MIME type using python-magic
        try:
            mime = magic.from_file(file_path, mime=True)
            
            if mime not in AudioValidator.SUPPORTED_FORMATS:
                logger.warning(f"Unexpected MIME type: {mime} for file {file_path}")
                # Still allow if extension is valid (some formats have multiple MIME types)
        
        except Exception as e:
            logger.warning(f"Failed to detect MIME type: {e}")
            # Continue if extension is valid
        
        return (True, None)
    
    @staticmethod
    def get_file_info(file_path: str) -> dict:
        """
        Get audio file information.
        
        Returns:
            {
                "size_bytes": int,
                "size_mb": float,
                "extension": str,
                "mime_type": str
            }
        """
        file_size = os.path.getsize(file_path)
        _, ext = os.path.splitext(file_path)
        
        mime = "unknown"
        try:
            mime = magic.from_file(file_path, mime=True)
        except:
            pass
        
        return {
            "size_bytes": file_size,
            "size_mb": round(file_size / (1024 * 1024), 2),
            "extension": ext.lower(),
            "mime_type": mime
        }
