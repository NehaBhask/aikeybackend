"""
Feature flags for modular development.
Each of 63 modules can be toggled independently.
"""
from pydantic_settings import BaseSettings


class FeatureFlags(BaseSettings):
    """Toggle features on/off for development."""
    
    # === CORE INTELLIGENCE ===
    MOOD_ESTIMATION: bool = True
    CROSS_APP_TRACKING: bool = True
    CLIPBOARD_INTELLIGENCE: bool = True
    
    # === SUGGESTION SYSTEMS ===
    N_GRAM_ENGINE: bool = True
    DUAL_SUGGESTION_SYSTEM: bool = False  # Not yet implemented
    
    # === ADVANCED FEATURES ===
    EMOJI_SUGGESTIONS: bool = False
    VOICE_INPUT: bool = True
    REAL_TIME_ERRORS: bool = False
    CODE_MODE: bool = True
    
    # === LLM ===
    USE_CLOUD_LLM: bool = True
    USE_LOCAL_LLM_FALLBACK: bool = True
    
    # === PRIVACY ===
    STM_AUTO_DELETE_ON_LOGOUT: bool = True
    SENSITIVE_APP_BLOCKING: bool = True
    
    # === PERFORMANCE ===
    PARALLEL_NGRAM_LLM: bool = True
    LLM_STREAMING_ENABLED: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Singleton instance
_features: FeatureFlags | None = None


def get_features() -> FeatureFlags:
    """Get feature flags singleton."""
    global _features
    if _features is None:
        _features = FeatureFlags()
    return _features
