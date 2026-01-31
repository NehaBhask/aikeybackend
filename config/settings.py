"""
Application Settings - Environment Variable Configuration.

This module defines ALL configuration parameters for the AI Keyboard backend.
Settings are loaded from environment variables (via .env file) using Pydantic.

Why Pydantic Settings:
    - Type-safe: All values are validated and coerced to correct types
    - Automatic .env loading: No need for manual dotenv calls
    - Validated defaults: If env var missing, use sensible defaults
    - IDE autocomplete: Settings object has type hints

Usage:
    from config import get_settings
    
    settings = get_settings()  # Returns cached singleton
    mongodb_url = settings.MONGODB_URL
    debug_mode = settings.DEBUG

Configuration Categories:
    1. APPLICATION: App metadata (name, version, environment)
    2. SERVER: HTTP server settings (host, port, workers)
    3. DATABASE: MongoDB connection and pool settings
    4. AUTH: JWT tokens and encryption keys
    5. LLM: Cloud (OpenRouter) and local (Ollama) LLM providers
    6. VOICE: Whisper speech-to-text configuration
    7. N-GRAM: Statistical prediction engine settings
    8. PERFORMANCE: Memory limits and debouncing
   9. CORS: Cross-origin resource sharing for web/extension
    10. WEBSOCKET: Real-time connection support
    11. LOGGING: Log levels and formats

Critical Security Notes:
    - SECRET_KEY: Must be 32+ chars, used for JWT signing. NEVER commit to Git.
    - STM_ENCRYPTION_KEY: Must be 32+ chars, used for AES-256 encryption of STM data.
    - API Keys: OpenRouter and OpenAI keys are optional but recommended for production.

Environment-Specific Defaults:
    - development: DEBUG=True, docs enabled, verbose logging
    - staging: DEBUG=False, docs enabled, production-like
    - production: DEBUG=False, docs disabled, minimal logging
"""
from typing import Optional, List
from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Main application configuration loaded from environment variables.
    
    All fields can be overridden via .env file or OS environment variables.
    Environment variable names must match field names exactly (case-sensitive).
    
    Example .env file:
        APP_NAME="AI Keyboard Backend"
        ENVIRONMENT=production
        DEBUG=False
        MONGODB_URL=mongodb+srv://user:pass@cluster0.mongodb.net/
        SECRET_KEY=your-32-character-secret-key-here
        STM_ENCRYPTION_KEY=another-32-character-key-here
        OPENROUTER_API_KEY=sk-or-v1-xxxxx
    """
    
    model_config = ConfigDict(
        env_file=".env",           # Load from .env file automatically
        case_sensitive=True,       # SECRET_KEY != secret_key
        extra='ignore'             # Ignore unknown fields in .env (prevents errors)
    )
    
    # ===== APPLICATION METADATA =====
    APP_NAME: str = "AI Keyboard Backend"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(default="development")  # development | staging | production
    DEBUG: bool = Field(default=True)  # Enable debug logging and /docs endpoint
    
    # ===== HTTP SERVER =====
    HOST: str = Field(default="0.0.0.0")  # 0.0.0.0 = all interfaces, 127.0.0.1 = localhost only
    PORT: int = Field(default=8000)
    WORKERS: int = Field(default=1)  # Gunicorn workers (production only)
    
    # ===== DATABASE (MongoDB Atlas) =====
    # Why MongoDB: Document store fits unstructured user data (varied apps, contexts)
    # Why Atlas: Managed service, auto-scaling, built-in backups
    MONGODB_URL: str = Field(
        default="mongodb+srv://user:pass@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
    )
    MONGODB_DB_NAME: str = Field(default="ai_keyboard")
    
    # Connection pool settings (Motor is async, needs smaller pools than pymongo)
    MONGODB_MAX_CONNECTIONS: int = Field(default=10)  # Max concurrent DB operations
    MONGODB_MIN_CONNECTIONS: int = Field(default=2)   # Keep-alive connections
    
    # ===== AUTHENTICATION & SECURITY =====
    # SECRET_KEY: Used for JWT token signing. MUST be 32+ characters.
    # Generate with: python -c "import secrets; print(secrets.token_urlsafe(32))"
    SECRET_KEY: str = Field(..., min_length=32)  # ... = REQUIRED field
    
    JWT_ALGORITHM: str = Field(default="HS256")  # HMAC-SHA256 (symmetric signing)
    
    # Token expiration: 30 days = 43200 minutes
    # Why so long: Desktop app doesn't want frequent re-auth
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=43200)
    
    # ===== ENCRYPTION =====
    # STM_ENCRYPTION_KEY: Used for AES-256 encryption of short-term memory data
    # Why encrypt STM: Contains sensitive user typing data (passwords, private messages)
    # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    STM_ENCRYPTION_KEY: str = Field(..., min_length=32)
    
    # ===== LLM - Cloud Provider (Primary) =====
    # OpenRouter: Unified API for multiple LLM providers (OpenAI, Anthropic, Google, etc.)
    # Why OpenRouter: Single API key, automatic fallbacks, cost optimization
    USE_CLOUD_LLM: bool = Field(default=True)  # Enable cloud LLM (disable for offline mode)
    OPENROUTER_API_KEY: Optional[str] = None   # Optional: If None, cloud LLM disabled
    
    # Model selection: https://openrouter.ai/docs#models
    # google/gemini-flash-1.5: Fast, cheap, good quality (recommended for suggestions)
    OPENROUTER_MODEL: str = Field(default="google/gemini-flash-1.5")
    
    # Timeout and retry settings for reliability
    OPENROUTER_TIMEOUT_SECONDS: int = Field(default=10)  # Max wait for LLM response
    OPENROUTER_MAX_RETRIES: int = Field(default=3)        # Retry on network errors
    
    # ===== LLM - Local Fallback (Secondary) =====
    # Ollama: Local LLM runtime (runs models on user's machine)
    # Why fallback: If OpenRouter is down or user is offline
    USE_LOCAL_LLM_FALLBACK: bool = Field(default=True)
    
    # Ollama default endpoint (localhost means same machine as backend)
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434")
    
    # Model selection: https://ollama.ai/library
    # phi3:mini: 3.8B params, fast, runs on CPU (recommended for local)
    OLLAMA_MODEL: str = Field(default="phi3:mini")
    
    # Shorter timeout for local (should be fast since it's on same machine)
    OLLAMA_TIMEOUT_SECONDS: int = Field(default=5)
    
    # ===== LLM FALLBACK STRATEGY =====
    # When should we fallback from OpenRouter → Ollama?
    LLM_FALLBACK_ENABLED: bool = Field(default=True)      # Master switch for fallback
    LLM_FALLBACK_ON_ERROR: bool = Field(default=True)     # 5xx errors from OpenRouter
    LLM_FALLBACK_ON_TIMEOUT: bool = Field(default=True)   # Request took > timeout
    LLM_FALLBACK_ON_OFFLINE: bool = Field(default=True)   # No internet connection
    
    # ===== VOICE INPUT =====
    # Whisper: OpenAI's speech-to-text model (via local or API)
    WHISPER_MODEL: str = Field(default="base")  # tiny | base | small | medium | large
    WHISPER_LANGUAGE: str = Field(default="en") # ISO 639-1 language code
    WHISPER_DEVICE: str = Field(default="cpu")  # cpu | cuda (GPU)
    
    # ===== N-GRAM ENGINE =====
    # N-gram: Statistical word prediction based on previous N-1 words
    NGRAM_SIZE: int = Field(default=3)  # Trigram (uses 2 previous words to predict 3rd)
    NGRAM_MAX_SUGGESTIONS: int = Field(default=3)  # Max words to return per request
    NGRAM_LATENCY_TARGET_MS: int = Field(default=10)  # Target response time (quality vs speed tradeoff)
    
    # Model storage path (relative to backend/ directory)
    NGRAM_MODEL_PATH: str = Field(default="models/ngram_model.pkl")
    
    # ===== PERFORMANCE & LIMITS =====
    # STM size limit: Prevent memory exhaustion from large sessions
    MAX_STM_SIZE_MB: int = Field(default=10)  # Per-user STM size limit
    
    # Debouncing: Wait N ms after keystroke before sending suggestion request
    # Prevents flooding server with requests while user is rapidly typing
    DEBOUNCE_MIN_MS: int = Field(default=500)   # Fast typers (70+ WPM)
    DEBOUNCE_MAX_MS: int = Field(default=1200)  # Slow typers (< 30 WPM)
    
    # ===== CORS (Cross-Origin Resource Sharing) =====
    # Allow requests from browser extensions and local dev servers
    # Why needed: Modern browsers block cross-origin requests by default
    CORS_ORIGINS: List[str] = Field(default=[
        "chrome-extension://*",     # Any Chrome extension
        "http://localhost:3000",    # React dev server
        "http://localhost:5173"     # Vite dev server
    ])
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True)  # Allow cookies/auth headers
    
    # ===== WEBSOCKET =====
    # WebSocket: Alternative to HTTP for real-time bidirectional communication
    # Use case: Stream suggestions as user types (lower latency than polling)
    WEBSOCKET_ENABLED: bool = Field(default=True)
    
    # ===== LOGGING =====
    LOG_LEVEL: str = Field(default="INFO")  # DEBUG | INFO | WARNING | ERROR | CRITICAL
    LOG_FORMAT: str = Field(default="json")  # json | text (json recommended for production)


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings singleton.
    
    This function is cached via @lru_cache, so Settings() is only
    instantiated once. Subsequent calls return the same instance.
    
    Why singleton:
        - Avoid re-reading .env file on every import
        - Consistent configuration across entire app
        - Enables easy mocking in tests
    
    Returns:
        Settings: Validated configuration object
    
    Example:
        from config import get_settings
        
        settings = get_settings()
        print(settings.MONGODB_URL)
        print(settings.DEBUG)
    """
    return Settings()
