"""
Clipboard intelligence - relevance scoring.
"""
from typing import List, Tuple
from datetime import datetime
import re
from collections import Counter
import math


class ClipboardScorer:
    """Score clipboard items by relevance to current context."""
    
    @staticmethod
    def calculate_word_frequency(text: str) -> Counter:
        """Calculate word frequency (TF)."""
        # Tokenize
        words = re.findall(r'\b\w+\b', text.lower())
        # Filter short words
        words = [w for w in words if len(w) > 2]
        return Counter(words)
    
    @staticmethod
    def calculate_similarity(text1: str, text2: str) -> float:
        """
        Calculate text similarity using Jaccard coefficient.
        
        Returns:
            Similarity score 0.0-1.0
        """
        if not text1 or not text2:
            return 0.0
        
        # Get word sets
        words1 = set(re.findall(r'\b\w+\b', text1.lower()))
        words2 = set(re.findall(r'\b\w+\b', text2.lower()))
        
        # Filter short words
        words1 = {w for w in words1 if len(w) > 2}
        words2 = {w for w in words2 if len(w) > 2}
        
        if not words1 or not words2:
            return 0.0
        
        # Jaccard similarity
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def calculate_temporal_decay(
        copied_at: datetime,
        current_time: datetime,
        half_life_minutes: float = 30.0
    ) -> float:
        """
        Calculate temporal decay score.
        
        Uses exponential decay: score = e^(-λt)
        where λ = ln(2) / half_life
        
        Returns:
            Decay score 0.0-1.0
        """
        # Time difference in minutes
        time_diff_seconds = (current_time - copied_at).total_seconds()
        time_diff_minutes = time_diff_seconds / 60.0
        
        # Decay constant
        lambda_decay = math.log(2) / half_life_minutes
        
        # Exponential decay
        score = math.exp(-lambda_decay * time_diff_minutes)
        
        return max(0.0, min(1.0, score))
    
    @staticmethod
    def score_clipboard_item(
        clipboard_content: str,
        clipboard_copied_at: datetime,
        current_text: str,
        current_time: datetime
    ) -> float:
        """
        Score a clipboard item for relevance.
        
        Combines:
        - Text similarity (40%)
        - Temporal relevance (30%)
        - Length penalty (30%)
        
        Returns:
            Relevance score 0.0-1.0
        """
        # Text similarity
        similarity = ClipboardScorer.calculate_similarity(
            clipboard_content,
            current_text
        )
        similarity_score = similarity * 0.4
        
        # Temporal relevance (decay over time)
        temporal_score = ClipboardScorer.calculate_temporal_decay(
            clipboard_copied_at,
            current_time,
            half_life_minutes=30.0
        ) * 0.3
        
        # Length penalty (prefer shorter, more focused clips)
        clip_length = len(clipboard_content)
        
        if clip_length < 50:
            length_score = 1.0  # Short = good
        elif clip_length < 200:
            length_score = 0.7  # Medium = okay
        elif clip_length < 1000:
            length_score = 0.4  # Long = less relevant
        else:
            length_score = 0.2  # Very long = low relevance
        
        length_score *= 0.3
        
        # Combined score
        total_score = similarity_score + temporal_score + length_score
        
        return min(1.0, total_score)
    
    @staticmethod
    def rank_clipboard_history(
        clipboard_history: List[dict],
        current_text: str,
        current_time: datetime = None
    ) -> List[Tuple[dict, float]]:
        """
        Rank clipboard items by relevance.
        
        Args:
            clipboard_history: List of {content, copied_at, source_app}
            current_text: Current text context
            current_time: Current timestamp (defaults to now)
        
        Returns:
            List of (clipboard_item, score) sorted by score descending
        """
        if current_time is None:
            current_time = datetime.utcnow()
        
        scored_items = []
        
        for item in clipboard_history:
            score = ClipboardScorer.score_clipboard_item(
                clipboard_content=item.get("content", ""),
                clipboard_copied_at=item.get("copied_at", current_time),
                current_text=current_text,
                current_time=current_time
            )
            
            scored_items.append((item, score))
        
        # Sort by score descending
        scored_items.sort(key=lambda x: x[1], reverse=True)
        
        return scored_items
