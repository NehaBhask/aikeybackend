"""
Mood estimation from behavioral signals.
"""
from typing import Dict, Tuple
from enum import Enum
from dataclasses import dataclass


class MoodState(str, Enum):
    """User mood states."""
    FOCUSED = "focused"
    STRESSED = "stressed"
    CASUAL = "casual"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    FRUSTRATED = "frustrated"


@dataclass
class BehavioralSignals:
    """Behavioral signals for mood estimation."""
    typing_speed_wpm: float = 0.0
    backspace_ratio: float = 0.0
    pause_duration_ms: int = 0
    rejection_count: int = 0
    acceptance_count: int = 0


class MoodEstimator:
    """
    Estimate user mood from behavioral signals.
    Pure algorithmic approach using scoring rules.
    """
    
    @staticmethod
    def estimate(signals: BehavioralSignals) -> Tuple[MoodState, float, Dict[str, float]]:
        """
        Estimate mood from signals.
        
        Returns:
            (mood, confidence, factor_scores)
        """
        scores = {
            MoodState.FOCUSED: 0.0,
            MoodState.STRESSED: 0.0,
            MoodState.CASUAL: 0.0,
            MoodState.CREATIVE: 0.0,
            MoodState.ANALYTICAL: 0.0,
            MoodState.FRUSTRATED: 0.0,
        }
        
        factor_scores = {}
        
        # === TYPING SPEED ANALYSIS ===
        typing_speed = signals.typing_speed_wpm
        
        if typing_speed > 60:
            # Fast typing
            scores[MoodState.FOCUSED] += 0.3
            scores[MoodState.STRESSED] += 0.2
            factor_scores["fast_typing"] = 0.3
        
        elif typing_speed > 40:
            # Moderate typing
            scores[MoodState.CASUAL] += 0.2
            scores[MoodState.ANALYTICAL] += 0.2
            factor_scores["moderate_typing"] = 0.2
        
        elif typing_speed > 0:
            # Slow typing
            scores[MoodState.CREATIVE] += 0.2
            scores[MoodState.CASUAL] += 0.1
            factor_scores["slow_typing"] = 0.2
        
        # === BACKSPACE RATIO ANALYSIS ===
        backspace_ratio = signals.backspace_ratio
        
        if backspace_ratio > 0.3:
            # High backspace ratio = errors/uncertainty
            scores[MoodState.FRUSTRATED] += 0.4
            scores[MoodState.STRESSED] += 0.3
            factor_scores["high_errors"] = 0.4
        
        elif backspace_ratio > 0.15:
            # Moderate errors = editing/refining
            scores[MoodState.ANALYTICAL] += 0.2
            scores[MoodState.CREATIVE] += 0.1
            factor_scores["moderate_errors"] = 0.2
        
        else:
            # Low errors = confident typing
            scores[MoodState.FOCUSED] += 0.3
            scores[MoodState.CASUAL] += 0.2
            factor_scores["low_errors"] = 0.3
        
        # === PAUSE DURATION ANALYSIS ===
        pause_ms = signals.pause_duration_ms
        
        if pause_ms > 2000:
            # Long pauses = thinking/distracted
            scores[MoodState.CREATIVE] += 0.3
            scores[MoodState.ANALYTICAL] += 0.2
            factor_scores["long_pauses"] = 0.3
        
        elif pause_ms > 800:
            # Moderate pauses = normal thinking
            scores[MoodState.FOCUSED] += 0.2
            scores[MoodState.CASUAL] += 0.1
            factor_scores["moderate_pauses"] = 0.2
        
        else:
            # Short pauses = rapid typing
            scores[MoodState.FOCUSED] += 0.2
            scores[MoodState.STRESSED] += 0.1
            factor_scores["short_pauses"] = 0.2
        
        # === SUGGESTION FEEDBACK ANALYSIS ===
        total_feedback = signals.rejection_count + signals.acceptance_count
        
        if total_feedback > 0:
            acceptance_rate = signals.acceptance_count / total_feedback
            
            if acceptance_rate > 0.7:
                # High acceptance = trusting AI
                scores[MoodState.FOCUSED] += 0.2
                scores[MoodState.CASUAL] += 0.1
                factor_scores["high_acceptance"] = 0.2
            
            elif acceptance_rate < 0.3:
                # Low acceptance = picky/frustrated
                scores[MoodState.FRUSTRATED] += 0.3
                scores[MoodState.ANALYTICAL] += 0.1
                factor_scores["low_acceptance"] = 0.3
        
        # === COMBINED PATTERNS ===
        
        # Stressed pattern: fast + high errors + short pauses
        if typing_speed > 50 and backspace_ratio > 0.25 and pause_ms < 500:
            scores[MoodState.STRESSED] += 0.5
            factor_scores["stressed_pattern"] = 0.5
        
        # Frustrated pattern: high errors + low acceptance
        if backspace_ratio > 0.3 and total_feedback > 0:
            if signals.acceptance_count / total_feedback < 0.3:
                scores[MoodState.FRUSTRATED] += 0.4
                factor_scores["frustrated_pattern"] = 0.4
        
        # Creative pattern: slow + long pauses
        if typing_speed < 40 and pause_ms > 1500:
            scores[MoodState.CREATIVE] += 0.3
            factor_scores["creative_pattern"] = 0.3
        
        # Focused pattern: fast + low errors + moderate pauses
        if typing_speed > 50 and backspace_ratio < 0.15:
            scores[MoodState.FOCUSED] += 0.4
            factor_scores["focused_pattern"] = 0.4
        
        # === SELECT TOP MOOD ===
        
        # Default to casual if no strong signals
        if all(score == 0.0 for score in scores.values()):
            return (MoodState.CASUAL, 0.3, {})
        
        # Get highest scoring mood
        top_mood = max(scores, key=scores.get)
        confidence = min(scores[top_mood], 1.0)  # Cap at 1.0
        
        # Normalize confidence (0.0-1.0)
        if confidence > 0.8:
            confidence = 0.9  # Very confident
        elif confidence > 0.5:
            confidence = 0.7  # Confident
        elif confidence > 0.3:
            confidence = 0.5  # Moderate
        else:
            confidence = 0.3  # Low confidence
        
        return (top_mood, confidence, factor_scores)
    
    @staticmethod
    def should_update(last_update_timestamp: float, current_timestamp: float) -> bool:
        """
        Check if mood should be updated.
        Rate limit: max once per 30 seconds.
        """
        return (current_timestamp - last_update_timestamp) > 30.0
