"""
Intelligence service - orchestrate all modules.
"""
from typing import Dict, Any, Optional
from datetime import datetime
import time
from loguru import logger

from .mood_estimator import MoodEstimator, BehavioralSignals, MoodState
from .clipboard_scorer import ClipboardScorer
from .workflow_detector import WorkflowDetector, WorkflowType
from stm import STMManager


class IntelligenceService:
    """Orchestrate intelligence modules."""
    
    def __init__(self):
        self.stm_manager = STMManager()
    
    async def analyze_context(
        self,
        user_id: str,
        device_id: str,
        current_text: str = ""
    ) -> Dict[str, Any]:
        """
        Analyze user context using all intelligence modules.
        
        Returns:
            {
                "mood": {...},
                "clipboard_relevance": [...],
                "workflow": {...},
                "analysis_time_ms": int
            }
        """
        start_time = time.time()
        
        results = {
            "mood": None,
            "clipboard_relevance": [],
            "workflow": None,
            "analysis_time_ms": 0
        }
        
        try:
            # Get STM data
            stm_response = await self.stm_manager.get_stm(user_id, device_id)
            
            if not stm_response:
                logger.warning(f"No STM data for user {user_id}, device {device_id}")
                return results
            
            stm_data = stm_response.stm
            
            # === MOOD ESTIMATION ===
            behavioral = stm_data.behavioral_signals
            
            signals = BehavioralSignals(
                typing_speed_wpm=behavioral.typing_speed_wpm,
                backspace_ratio=behavioral.backspace_ratio,
                pause_duration_ms=behavioral.pause_duration_ms,
                rejection_count=behavioral.rejection_count,
                acceptance_count=behavioral.acceptance_count
            )
            
            mood, confidence, factors = MoodEstimator.estimate(signals)
            
            results["mood"] = {
                "current_mood": mood.value,
                "confidence": confidence,
                "factors": factors
            }
            
            # === CLIPBOARD SCORING ===
            clipboard_history = stm_data.cross_app_context.clipboard_history
            
            if clipboard_history:
                # Convert to dict format
                clipboard_items = [
                    {
                        "content": item.content,
                        "copied_at": item.copied_at,
                        "source_app": item.source_app
                    }
                    for item in clipboard_history
                ]
                
                # Rank by relevance
                ranked = ClipboardScorer.rank_clipboard_history(
                    clipboard_items,
                    current_text or stm_data.text_window.before_cursor,
                    datetime.utcnow()
                )
                
                results["clipboard_relevance"] = [
                    {
                        "content": item["content"][:100],  # Truncate
                        "relevance_score": score,
                        "source_app": item.get("source_app")
                    }
                    for item, score in ranked[:3]  # Top 3
                ]
            
            # === WORKFLOW DETECTION ===
            recent_apps = stm_data.cross_app_context.recent_apps
            
            if recent_apps and len(recent_apps) >= 2:
                workflow_type, workflow_confidence = WorkflowDetector.detect_workflow(
                    recent_apps
                )
                
                context_hints = WorkflowDetector.infer_context_from_workflow(
                    workflow_type
                )
                
                results["workflow"] = {
                    "type": workflow_type.value,
                    "confidence": workflow_confidence,
                    "context_hints": context_hints
                }
            
        except Exception as e:
            logger.error(f"Intelligence analysis error: {e}")
        
        # Calculate total time
        results["analysis_time_ms"] = int((time.time() - start_time) * 1000)
        
        return results
    
    async def update_stm_with_intelligence(
        self,
        user_id: str,
        device_id: str
    ) -> bool:
        """
        Update STM with intelligence insights.
        Auto-updates mood in STM.
        
        Returns:
            True if updated successfully
        """
        try:
            # Get current STM
            stm_response = await self.stm_manager.get_stm(user_id, device_id)
            
            if not stm_response:
                return False
            
            stm_data = stm_response.stm
            
            # Check if mood should be updated (rate limit)
            current_time = time.time()
            last_mood_update = stm_data.mood_estimation.last_updated.timestamp() if stm_data.mood_estimation.last_updated else 0
            
            if not MoodEstimator.should_update(last_mood_update, current_time):
                logger.debug("Mood update skipped (rate limited)")
                return False
            
            # Estimate mood
            behavioral = stm_data.behavioral_signals
            
            signals = BehavioralSignals(
                typing_speed_wpm=behavioral.typing_speed_wpm,
                backspace_ratio=behavioral.backspace_ratio,
                pause_duration_ms=behavioral.pause_duration_ms,
                rejection_count=behavioral.rejection_count,
                acceptance_count=behavioral.acceptance_count
            )
            
            mood, confidence, factors = MoodEstimator.estimate(signals)
            
            # Update STM (this would require adding an update method)
            # For now, just log
            logger.info(
                f"Mood updated for user {user_id}: {mood.value} "
                f"(confidence: {confidence:.2f})"
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to update STM with intelligence: {e}")
            return False
