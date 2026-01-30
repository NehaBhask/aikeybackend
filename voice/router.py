"""
Voice API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from typing import Optional
from loguru import logger

from .schemas import (
    TranscriptionResponse,
    LanguageDetectionResponse,
    VoiceStatsResponse
)
from .service import VoiceService
from .validator import AudioValidator
from auth.router import get_current_user_data


router = APIRouter(prefix="/voice", tags=["Voice"])


def get_voice_service() -> VoiceService:
    """Get voice service instance."""
    return VoiceService()


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file (WAV, MP3, M4A, WebM, FLAC)"),
    language: Optional[str] = Form(None, description="Language code (e.g., 'en', 'es')"),
    prompt: Optional[str] = Form(None, description="Context prompt for better accuracy"),
    user_data: tuple = Depends(get_current_user_data),
    voice_service: VoiceService = Depends(get_voice_service)
):
    """
    Transcribe audio to text using Whisper.
    
    - Upload audio file (max 25MB)
    - Supports: WAV, MP3, M4A, WebM, FLAC
    - Auto-detects language if not specified
    - Returns transcription with confidence score
    """
    user_id, _ = user_data
    temp_file_path = None
    
    try:
        # Read file content
        content = await audio.read()
        
        # Save temporarily
        temp_file_path = await voice_service.save_upload(
            content,
            audio.filename or "audio.wav"
        )
        
        # Get file info for logging
        file_info = AudioValidator.get_file_info(temp_file_path)
        logger.info(
            f"Transcription request: user={user_id}, "
            f"file={audio.filename}, size={file_info['size_mb']}MB"
        )
        
        # Transcribe
        result = await voice_service.transcribe_audio(
            audio_file_path=temp_file_path,
            language=language,
            prompt=prompt,
            use_cache=True
        )
        
        logger.info(
            f"Transcription complete: {len(result['text'])} chars, "
            f"language={result['language']}, "
            f"time={result['processing_time_ms']}ms, "
            f"cache={result['from_cache']}"
        )
        
        return TranscriptionResponse(**result)
    
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {str(e)}"
        )
    
    finally:
        # Cleanup temp file
        if temp_file_path:
            voice_service.cleanup_temp_file(temp_file_path)


@router.post("/detect-language", response_model=LanguageDetectionResponse)
async def detect_language(
    audio: UploadFile = File(..., description="Audio file"),
    user_data: tuple = Depends(get_current_user_data),
    voice_service: VoiceService = Depends(get_voice_service)
):
    """
    Detect language from audio file.
    
    - Faster than full transcription
    - Returns ISO-639-1 language code
    """
    temp_file_path = None
    
    try:
        # Read and save file
        content = await audio.read()
        temp_file_path = await voice_service.save_upload(content, audio.filename or "audio.wav")
        
        # Detect language (via transcription)
        result = await voice_service.transcribe_audio(
            audio_file_path=temp_file_path,
            use_cache=True
        )
        
        return LanguageDetectionResponse(
            language=result["language"],
            confidence=result["confidence"]
        )
    
    except Exception as e:
        logger.error(f"Language detection error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    
    finally:
        if temp_file_path:
            voice_service.cleanup_temp_file(temp_file_path)


@router.get("/stats", response_model=VoiceStatsResponse)
async def get_voice_stats(
    user_data: tuple = Depends(get_current_user_data),
    voice_service: VoiceService = Depends(get_voice_service)
):
    """
    Get voice service statistics.
    
    - Supported formats
    - Cache stats
    - Limits
    """
    cache_stats = voice_service.get_cache_stats()
    
    return VoiceStatsResponse(
        cache_stats=cache_stats,
        supported_formats=list(AudioValidator.SUPPORTED_EXTENSIONS),
        max_file_size_mb=AudioValidator.MAX_FILE_SIZE / (1024 * 1024)
    )


@router.get("/health")
async def voice_health_check(
    voice_service: VoiceService = Depends(get_voice_service)
):
    """
    Check voice service health.
    
    - Whisper API availability
    - Temp directory status
    """
    health = {
        "whisper_configured": bool(voice_service.whisper_client.api_key),
        "temp_dir": str(voice_service.temp_dir),
        "temp_dir_exists": voice_service.temp_dir.exists()
    }
    
    return health
