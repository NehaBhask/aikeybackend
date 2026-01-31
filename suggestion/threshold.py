"""
Dynamic Confidence Thresholds - Mood-Based Adaptive Filtering.

Strategy:
    - Mood baselines: focused=0.75 (strict), frustrated=0.50 (lenient)
    - Acceptance rate: >80% → lower threshold (-0.05), <30% → raise (+0.10)
    - Recent dismissals: ≥3 → back off (+0.15), avoid annoying user
    - N-gram vs LLM: Separate thresholds (N-gram=0.30-0.60, LLM uses mood)

Design: User behavior drives threshold adjustments in real-time for better UX.
"""
from typing import Tuple
from enum import Enum


class MoodState(str, Enum):
    """User mood states."""
    FOCUSED = "focused"
    STRESSED = "stressed"
    CASUAL = "casual"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    FRUSTRATED = "frustrated"


class ThresholdCalculator:
    """Calculate dynamic confidence thresholds based on context."""
    
    # Base confidence thresholds per mood
    MOOD_THRESHOLDS = {
        MoodState.FOCUSED: 0.75,      # High bar - only high-quality suggestions
        MoodState.STRESSED: 0.60,     # Lower bar - user needs quick help
        MoodState.CASUAL: 0.65,       # Moderate bar
        MoodState.CREATIVE: 0.55,     # Lower bar - encourage exploration
        MoodState.ANALYTICAL: 0.70,   # Higher bar - precision matters
        MoodState.FRUSTRATED: 0.50,   # Lowest bar - provide more help
    }
    
    @staticmethod
    def calculate_threshold(
        mood: str,
        acceptance_rate: float,
        recent_dismissals: int = 0
    ) -> Tuple[float, dict]:
        """
        Calculate dynamic confidence threshold.
        
        Args:
            mood: Current user mood
            acceptance_rate: Recent suggestion acceptance rate (0.0-1.0)
            recent_dismissals: Number of recent dismissals in session
        
        Returns:
            (threshold, adjustment_factors)
        """
        # Start with mood-based threshold
        base_threshold = ThresholdCalculator.MOOD_THRESHOLDS.get(
            mood,
            0.65  # Default
        )
        
        adjustments = {}
        threshold = base_threshold
        
        # === ACCEPTANCE RATE ADJUSTMENT ===
        if acceptance_rate > 0.8:
            # High acceptance - can lower threshold (user trusts AI)
            acceptance_adj = -0.05
            threshold += acceptance_adj
            adjustments["high_acceptance"] = acceptance_adj
        
        elif acceptance_rate < 0.3:
            # Low acceptance - raise threshold (user is picky)
            acceptance_adj = 0.10
            threshold += acceptance_adj
            adjustments["low_acceptance"] = acceptance_adj
        
        # === RECENT DISMISSALS ADJUSTMENT ===
        if recent_dismissals >= 3:
            # Back off - user rejecting suggestions
            dismissal_adj = 0.15
            threshold += dismissal_adj
            adjustments["high_dismissals"] = dismissal_adj
        
        elif recent_dismissals >= 2:
            # Moderate backoff
            dismissal_adj = 0.08
            threshold += dismissal_adj
            adjustments["moderate_dismissals"] = dismissal_adj
        
        # === CLAMP THRESHOLD ===
        # Never go below 0.40 or above 0.90
        threshold = max(0.40, min(0.90, threshold))
        
        return (threshold, adjustments)
    
    @staticmethod
    def should_show_suggestion(
        confidence: float,
        threshold: float,
        suggestion_type: str = "completion"
    ) -> bool:
        """
        Determine if suggestion should be shown.
        
        Args:
            confidence: Suggestion confidence score
            threshold: Current dynamic threshold
            suggestion_type: Type of suggestion
        
        Returns:
            True if should show, False otherwise
        """
        # Corrections have lower threshold (always helpful)
        if suggestion_type == "correction":
            adjusted_threshold = threshold - 0.10
        else:
            adjusted_threshold = threshold
        
        return confidence >= adjusted_threshold
    
    @staticmethod
    def calculate_ngram_threshold(
        llm_available: bool,
        typing_speed_wpm: float = 0.0
    ) -> float:
        """
        Calculate threshold for N-gram suggestions.
        
        N-gram threshold is lower because:
        - Instant feedback (\u003c10ms)
        - Less disruptive
        - Familiar autocomplete pattern
        
        Args:
            llm_available: Whether LLM suggestion is also available
            typing_speed_wpm: Current typing speed
        
        Returns:
            N-gram confidence threshold
        """
        base_threshold = 0.30  # Lower than LLM
        
        # If LLM is available, raise N-gram bar slightly
        if llm_available:
            base_threshold = 0.40
        
        # Fast typers prefer less interruption
        if typing_speed_wpm > 70:
            base_threshold += 0.10
        
        return min(0.60, base_threshold)  # Cap at 0.60
