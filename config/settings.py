"""
Application settings loaded from environment variables.
"""
from typing import Optional, List
from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Main application configuration."""
    
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra='ignore'  # Ignore extra fields from .env
    )
    
    # === APPLICATION ===
    APP_NAME: str = "AI Keyboard Backend"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=True)
    
    # === SERVER ===
    HOST: str = Field(default="0.0.0.0")
    PORT: int = Field(default=8000)
    WORKERS: int = Field(default=1)
    
    # === DATABASE (MongoDB Atlas) ===
    MONGODB_URL: str = Field(
        default="mongodb+srv://user:pass@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
    )
    MONGODB_DB_NAME: str = Field(default="ai_keyboard")
    MONGODB_MAX_CONNECTIONS: int = Field(default=10)
    MONGODB_MIN_CONNECTIONS: int = Field(default=2)
    
    # === AUTH ===
    SECRET_KEY: str = Field(..., min_length=32)  # Required
    JWT_ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=43200)  # 30 days
    
    # === ENCRYPTION ===
    STM_ENCRYPTION_KEY: str = Field(..., min_length=32)  # Required
    
    # === LLM - Cloud (Primary) ===
    USE_CLOUD_LLM: bool = Field(default=True)
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_MODEL: str = Field(default="google/gemini-flash-1.5")
    OPENROUTER_TIMEOUT_SECONDS: int = Field(default=10)
    OPENROUTER_MAX_RETRIES: int = Field(default=3)
    
    # === LLM - Local Fallback ===
    USE_LOCAL_LLM_FALLBACK: bool = Field(default=True)
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434")
    OLLAMA_MODEL: str = Field(default="phi3:mini")
    OLLAMA_TIMEOUT_SECONDS: int = Field(default=5)
    
    # === LLM Fallback Strategy ===
    LLM_FALLBACK_ENABLED: bool = Field(default=True)
    LLM_FALLBACK_ON_ERROR: bool = Field(default=True)
    LLM_FALLBACK_ON_TIMEOUT: bool = Field(default=True)
    LLM_FALLBACK_ON_OFFLINE: bool = Field(default=True)
    
    # === VOICE ===
    WHISPER_MODEL: str = Field(default="base")
    WHISPER_LANGUAGE: str = Field(default="en")
    WHISPER_DEVICE: str = Field(default="cpu")
    
    # === N-GRAM ===
    NGRAM_SIZE: int = Field(default=3)
    NGRAM_MAX_SUGGESTIONS: int = Field(default=3)
    NGRAM_LATENCY_TARGET_MS: int = Field(default=10)
    NGRAM_MODEL_PATH: str = Field(default="models/ngram_model.pkl")
    
    # === PERFORMANCE ===
    MAX_STM_SIZE_MB: int = Field(default=10)
    DEBOUNCE_MIN_MS: int = Field(default=500)
    DEBOUNCE_MAX_MS: int = Field(default=1200)
    
    # === CORS ===
    CORS_ORIGINS: List[str] = Field(default=[
        "chrome-extension://*",
        "http://localhost:3000",
        "http://localhost:5173"
    ])
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True)
    
    # === WEBSOCKET ===
    WEBSOCKET_ENABLED: bool = Field(default=True)
    
    # === LOGGING ===
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FORMAT: str = Field(default="json")


@lru_cache()
def get_settings() -> Settings:
    """Get settings singleton."""
    return Settings()
