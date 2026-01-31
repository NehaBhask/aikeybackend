"""
Hybrid Suggestion Engine - Combines N-gram + LLM Intelligence.

Core responsibilities:
    - Parallel execution: N-gram (<10ms) + LLM (~150ms) simultaneously
    - Mood-based thresholds: Adjust confidence bars based on user state
    - Quality filtering: Dedupe, blacklist, hallucination detection
    - Feedback learning: Adapt thresholds from user acceptance/rejection

Design: N-gram provides instant word completions, LLM adds context-aware sentences.
Both filtered and combined based on dynamic quality thresholds.
"""
import time
from typing import List, Optional, Dict, Tuple
from loguru import logger

from suggestion.schemas import (
    Suggestion,
    SuggestionType,
    SuggestionSource,
    HybridSuggestionRequest,
    HybridSuggestionResponse,
)
from suggestion.quality_filter import QualityFilter
from suggestion.threshold import ThresholdCalculator

# Import from other modules
from ngram.service import NGramService
from llm.service import LLMService
from stm.manager import STMManager
from intelligence.mood_estimator import MoodEstimator, BehavioralSignals


class SuggestionEngine:
    """
    Core suggestion orchestrator.
    
    Responsibilities:
    1. Coordinate N-gram + LLM suggestions in parallel
    2. Apply quality filtering
    3. Calculate dynamic confidence thresholds
    4. Rank and deduplicate suggestions
    5. Track latency per component
    """
    
    def __init__(
        self,
        ngram_service: NGramService,
        llm_service: LLMService,
        stm_manager: STMManager
    ):
        self.ngram_service = ngram_service
        self.llm_service = llm_service
        self.stm_manager = stm_manager
        self.quality_filter = QualityFilter()
        self.threshold_calculator = ThresholdCalculator()
    
    async def get_hybrid_suggestion(
        self,
        request: HybridSuggestionRequest
    ) -> HybridSuggestionResponse:
        """
        Get hybrid suggestion (N-gram + LLM).
        
        Flow:
        1. Get STM context
        2. Estimate mood
        3. Calculate thresholds
        4. Get N-gram suggestions (fast, \u003c10ms)
        5. Get LLM completion (slower, ~150ms) - parallel if possible
        6. Apply quality filtering
        7. Combine and rank
        8. Return response
        """
        start_time = time.time()
        latency_breakdown = {}
        
        # === 1. GET STM CONTEXT ===
        stm_start = time.time()
        stm_data = await self.stm_manager.get_session(request.user_id)
        latency_breakdown["stm_fetch_ms"] = int((time.time() - stm_start) * 1000)
        
        # === 2. ESTIMATE MOOD ===
        mood_start = time.time()
        mood, mood_confidence = self._extract_mood(stm_data)
        latency_breakdown["mood_estimation_ms"] = int((time.time() - mood_start) * 1000)
        
        # === 3. CALCULATE THRESHOLDS ===
        threshold_start = time.time()
        
        behavioral = stm_data.get("behavioral_signals", {}) if stm_data else {}
        acceptance_rate = behavioral.get("suggestion_acceptance_rate", 0.5)
        recent_dismissals = behavioral.get("recent_dismissal_count", 0)
        
        llm_threshold, threshold_factors = self.threshold_calculator.calculate_threshold(
            mood=mood,
            acceptance_rate=acceptance_rate,
            recent_dismissals=recent_dismissals
        )
        
        ngram_threshold = self.threshold_calculator.calculate_ngram_threshold(
            llm_available=request.include_llm,
            typing_speed_wpm=behavioral.get("typing_speed_wpm", 0.0)
        )
        
        latency_breakdown["threshold_calc_ms"] = int((time.time() - threshold_start) * 1000)
        
        # === 4. GET N-GRAM SUGGESTIONS ===
        ngram_start = time.time()
        ngram_words = await self._get_ngram_suggestions(
            request.text_before_cursor,
            request.user_id,
            request.max_ngram_suggestions,
            ngram_threshold
        )
        latency_breakdown["ngram_ms"] = int((time.time() - ngram_start) * 1000)
        
        # === 5. GET LLM COMPLETION ===
        llm_completion = None
        llm_confidence = None
        
        if request.include_llm:
            llm_start = time.time()
            llm_completion, llm_confidence = await self._get_llm_suggestion(
                request.text_before_cursor,
                request.text_after_cursor,
                request.user_id,
                request.app_context,
                stm_data,
                llm_threshold
            )
            latency_breakdown["llm_ms"] = int((time.time() - llm_start) * 1000)
        
        # === 6. COMBINE SUGGESTIONS ===
        combine_start = time.time()
        combined_suggestions = self._combine_suggestions(
            ngram_words=ngram_words,
            llm_completion=llm_completion,
            llm_confidence=llm_confidence,
            context_before=request.text_before_cursor,
            context_after=request.text_after_cursor or ""
        )
        latency_breakdown["combine_rank_ms"] = int((time.time() - combine_start) * 1000)
        
        # === 7. CALCULATE TOTAL LATENCY ===
        total_latency_ms = int((time.time() - start_time) * 1000)
        
        return HybridSuggestionResponse(
            ngram_words=ngram_words,
            llm_completion=llm_completion,
            llm_confidence=llm_confidence,
            combined_suggestions=combined_suggestions,
            latency_breakdown=latency_breakdown,
            total_latency_ms=total_latency_ms
        )
    
    async def _get_ngram_suggestions(
        self,
        text_before: str,
        user_id: str,
        max_suggestions: int,
        threshold: float
    ) -> List[str]:
        """Get N-gram word completions."""
        try:
            # Get predictions from N-gram service
            predictions = await self.ngram_service.predict(
                context=text_before,
                user_id=user_id,
                limit=max_suggestions
            )
            
            # Filter by threshold
            filtered = []
            for word, confidence in predictions:
                if confidence >= threshold:
                    # Apply quality filter
                    filtered_word = self.quality_filter.filter_suggestion(
                        word,
                        text_before,
                        min_length=self.quality_filter.MIN_WORD_LENGTH
                    )
                    if filtered_word:
                        filtered.append(filtered_word)
            
            return filtered[:max_suggestions]
        
        except Exception as e:
            logger.error(f"N-gram suggestion error: {e}")
            return []
    
    async def _get_llm_suggestion(
        self,
        text_before: str,
        text_after: Optional[str],
        user_id: str,
        app_context: Optional[dict],
        stm_data: Optional[dict],
        threshold: float
    ) -> Tuple[Optional[str], Optional[float]]:
        """Get LLM completion."""
        try:
            # Build context for LLM
            llm_context = {
                "text_before": text_before,
                "text_after": text_after,
                "app_context": app_context,
                "stm_data": stm_data,
                "user_id": user_id,
            }
            
            # Get LLM completion
            result = await self.llm_service.complete(
                context=llm_context,
                max_tokens=50,  # Short completion
                temperature=0.7
            )
            
            suggestion_text = result.get("text", "")
            confidence = result.get("confidence", 0.0)
            
            # Validate LLM suggestion
            is_valid, filtered, reason = self.quality_filter.validate_llm_suggestion(
                suggestion_text,
                text_before,
                max_length=150
            )
            
            if not is_valid:
                logger.debug(f"LLM suggestion rejected: {reason}")
                return (None, None)
            
            # Check threshold
            if confidence < threshold:
                logger.debug(f"LLM confidence {confidence:.2f} below threshold {threshold:.2f}")
                return (None, None)
            
            return (filtered, confidence)
        
        except Exception as e:
            logger.error(f"LLM suggestion error: {e}")
            return (None, None)
    
    def _combine_suggestions(
        self,
        ngram_words: List[str],
        llm_completion: Optional[str],
        llm_confidence: Optional[float],
        context_before: str,
        context_after: str
    ) -> List[Suggestion]:
        """
        Combine N-gram and LLM suggestions.
        
        Priority:
        1. LLM completion (if high confidence)
        2. N-gram words
        """
        combined = []
        
        # === ADD LLM COMPLETION ===
        if llm_completion and llm_confidence:
            combined.append(Suggestion(
                text=llm_completion,
                type=SuggestionType.COMPLETION,
                source=SuggestionSource.LLM,
                confidence=llm_confidence,
                metadata={"priority": "high"}
            ))
        
        # === ADD N-GRAM WORDS ===
        for word in ngram_words:
            # Calculate confidence (N-gram service should provide this)
            # For now, use a heuristic based on position
            position_confidence = 1.0 - (ngram_words.index(word) * 0.15)
            
            combined.append(Suggestion(
                text=word,
                type=SuggestionType.COMPLETION,
                source=SuggestionSource.NGRAM,
                confidence=max(0.4, position_confidence),
                metadata={"priority": "medium"}
            ))
        
        # === DEDUPLICATE ===
        # Remove suggestions with similar text
        unique_texts = set()
        deduplicated = []
        
        for suggestion in combined:
            text_lower = suggestion.text.lower().strip()
            if text_lower not in unique_texts:
                unique_texts.add(text_lower)
                deduplicated.append(suggestion)
        
        # === RANK BY CONFIDENCE ===
        deduplicated.sort(key=lambda s: s.confidence, reverse=True)
        
        return deduplicated
    
    def _extract_mood(self, stm_data: Optional[dict]) -> Tuple[str, float]:
        """Extract mood from STM data."""
        if not stm_data:
            return ("casual", 0.3)
        
        mood_data = stm_data.get("mood_estimation", {})
        current_mood = mood_data.get("current_mood", "casual")
        confidence = mood_data.get("confidence", 0.3)
        
        return (current_mood, confidence)
    
    async def update_feedback(
        self,
        user_id: str,
        suggestion_text: str,
        accepted: bool,
        time_to_decision_ms: int
    ) -> None:
        """
        Update based on user feedback.
        
        This will be called by feedback service.
        Engine uses this to adjust thresholds.
        """
        # Log feedback
        logger.info(
            f"Suggestion feedback: user={user_id}, "
            f"accepted={accepted}, time_to_decision={time_to_decision_ms}ms"
        )
        
        # Update STM behavioral signals
        try:
            stm_data = await self.stm_manager.get_session(user_id)
            if stm_data:
                behavioral = stm_data.get("behavioral_signals", {})
                
                # Update acceptance rate
                total = behavioral.get("total_suggestions", 0) + 1
                accepted_count = behavioral.get("accepted_suggestions", 0)
                if accepted:
                    accepted_count += 1
                
                behavioral["total_suggestions"] = total
                behavioral["accepted_suggestions"] = accepted_count
                behavioral["suggestion_acceptance_rate"] = accepted_count / total if total > 0 else 0.0
                
                # Update dismissal count (sliding window)
                if not accepted:
                    behavioral["recent_dismissal_count"] = behavioral.get("recent_dismissal_count", 0) + 1
                else:
                    behavioral["recent_dismissal_count"] = max(0, behavioral.get("recent_dismissal_count", 0) - 1)
                
                # Update STM
                stm_data["behavioral_signals"] = behavioral
                await self.stm_manager.update_session(user_id, stm_data)
        
        except Exception as e:
            logger.error(f"Failed to update feedback: {e}")
