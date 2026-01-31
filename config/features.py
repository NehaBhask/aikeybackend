"""
Feature Flags - Modular Development Toggle System.

This module provides runtime feature toggles for enabling/disabling
subsystems without code changes. Feature flags allow:
    - Safe rollout: Test new features with subset of users
    - Kill switch: Instantly disable buggy features in production
    - Development: Work on features in isolation
    - Performance: Disable expensive features when not needed

Why Feature Flags:
    - Decouple deployment from release (deploy dark, release later)
    - A/B testing: Enable for specific users to measure impact
    - Emergency rollback: Disable without redeployment
    - Gradual rollout: 1% → 10% → 50% → 100% of users

Usage:
    from config import get_features
    
    features = get_features()
    
    if features.MOOD_ESTIMATION:
        mood = estimate_user_mood(signals)
    else:
        mood = "casual"  # Default mode

Feature Categories:
    1. CORE INTELLIGENCE: Mood, clipboard, cross-app tracking
    2. SUGGESTION SYSTEMS: N-gram, dual-model, emoji
    3. ADVANCED FEATURES: Voice, error detection, code mode
    4. LLM: Cloud vs local provider selection
    5. PRIVACY: Auto-delete, sensitive app blocking
    6. PERFORMANCE: Parallelization, streaming

Design Decision:
    Why separate from Settings?
        - Settings: Infrastructure config (DB URLs, API keys)
        - Features: Business logic toggles (which features to enable)
        - Different update frequency: Features change often, settings rarely
        
    Why singleton:
        - Consistent flags across all requests
        - Avoid re-reading .env on every check
        - Enables dynamic updates (future: load from database)
"""
from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class FeatureFlags(BaseSettings):
    """
    Feature toggle configuration.
    
    All flags default to sensible values for development.
    Override via .env file or environment variables.
    
    Example .env:
        MOOD_ESTIMATION=true
        VOICE_INPUT=false
        USE_CLOUD_LLM=true
    
    Flag States:
        True: Feature enabled globally for all users
        False: Feature disabled, code path skipped
    
    Future Enhancement:
        Replace bool with FeatureConfig(enabled: bool, users: List[str])
        to support per-user feature flags for A/B testing.
    """
    
    # ===== CORE INTELLIGENCE =====
    # Mood estimation: Infer user state from typing behavior
    # Why: Adjust suggestion aggressiveness based on user focus level
    # Performance: ~1ms overhead per request
    MOOD_ESTIMATION: bool = True
    
    # Cross-app tracking: Remember what apps user switches between
    # Why: Detect workflows (browser → Word = research writing)
    # Privacy: Only stores app names, not content
    CROSS_APP_TRACKING: bool = True
    
    # Clipboard intelligence: Rank clipboard history by relevance
    # Why: Suggest recently copied text when relevant
    # Privacy: Only ranks, doesn't send clipboard to server
    CLIPBOARD_INTELLIGENCE: bool = True
    
    # ===== SUGGESTION SYSTEMS =====
    # N-gram engine: Fast statistical word prediction
    # Why: <10ms latency, works offline, no API costs
    # Tradeoff: Less context-aware than LLM
    N_GRAM_ENGINE: bool = True
    
    # Dual suggestion system: Show both N-gram AND LLM results
    # Why: User chooses best suggestion from different sources
    # Tradeoff: More screen space, potential confusion
    # Status: Not yet implemented (placeholder for future)
    DUAL_SUGGESTION_SYSTEM: bool = False
    
    # ===== ADVANCED FEATURES =====
    # Emoji suggestions: Suggest emojis based on text sentiment
    # Why: Faster than typing emoji picker
    # Status: Not yet implemented
    EMOJI_SUGGESTIONS: bool = False
    
    # Voice input: Speech-to-text using Whisper
    # Why: Accessibility, hands-free input
    # Requirements: Whisper model downloaded locally
    VOICE_INPUT: bool = True
    
    # Real-time error detection: Flag typos/grammar as user types
    # Why: Proactive correction vs reactive (after sentence)
    # Status: Not yet implemented
    REAL_TIME_ERRORS: bool = False
    
    # Code mode: Language-specific suggestions for programming
    # Why: Autocomplete imports, function signatures, etc.
    # Activate: When user types in IDE or using code-like syntax
    CODE_MODE: bool = True
    
    # ===== LLM PROVIDER SELECTION =====
    # Cloud LLM: Use OpenRouter for high-quality suggestions
    # Why: Better context understanding, more accurate
    # Tradeoff: Network latency (~150ms), API costs
    USE_CLOUD_LLM: bool = True
    
    # Local LLM fallback: Use Ollama when cloud is unavailable
    # Why: Offline support, zero API cost, privacy
    # Tradeoff: Lower quality, requires local GPU/CPU
    USE_LOCAL_LLM_FALLBACK: bool = True
    
    # ===== PRIVACY & SECURITY =====
    # STM auto-delete on logout: Clear all session data
    # Why: Privacy - don't persist sensitive typing data
    # Tradeoff: User loses personalization across sessions
    STM_AUTO_DELETE_ON_LOGOUT: bool = True
    
    # Sensitive app blocking: Don't send data from password managers, banks, etc.
    # Why: Prevent leaking credentials to suggestion service
    # Implementation: Extension checks app name against blocklist
    SENSITIVE_APP_BLOCKING: bool = True
    
    # ===== PERFORMANCE OPTIMIZATIONS =====
    # Parallel N-gram/LLM: Request both simultaneously
    # Why: Total latency = max(ngram, llm) instead of ngram + llm
    # Tradeoff: Higher server load (2x requests)
    # Current status: Requests run sequentially (not parallel yet)
    PARALLEL_NGRAM_LLM: bool = True
    
    # LLM streaming: Stream tokens as they're generated
    # Why: Show suggestions faster (don't wait for full completion)
    # Requirements: WebSocket or SSE support
    # Status: Not yet implemented
    LLM_STREAMING_ENABLED: bool = True
    
    # Pydantic config for loading from .env
    model_config = ConfigDict(
        env_file=".env",        # Load environment variables from .env
        case_sensitive=True,    # MOOD_ESTIMATION != mood_estimation
        extra='ignore'          # Ignore unknown fields in .env
    )


# ===== SINGLETON INSTANCE =====
# Global variable holding the single FeatureFlags instance
# Why global: Simpler than dependency injection for feature checks
_features: FeatureFlags | None = None


def get_features() -> FeatureFlags:
    """
    Get feature flags singleton.
    
    This function ensures only one FeatureFlags instance exists.
    First call instantiates, subsequent calls return cached instance.
    
    Why singleton:
        - Consistent flags across all modules
        - Avoid re-parsing .env on every import
        - Future: Allows runtime flag updates (reload without restart)
    
    Returns:
        FeatureFlags: Global feature configuration
    
    Example:
        from config import get_features
        
        features = get_features()
        
        if features.MOOD_ESTIMATION:
            mood = MoodEstimator.estimate(signals)
        
        if features.USE_CLOUD_LLM:
            result = await openrouter_client.complete(prompt)
    
    Design Note:
        Uses global variable instead of @lru_cache to allow future
        dynamic reloading (e.g., reload flags from database every 5 minutes).
    """
    global _features
    
    # Lazy initialization: Create on first access
    if _features is None:
        _features = FeatureFlags()
    
    return _features
