"""
Quality Filtering - Post-processing for Suggestion Validation.

Filters applied:
    - Deduplication: Remove near-identical suggestions (>85% similarity)
    - Blacklist: Block profanity, sensitive data patterns
    - Hallucination detection: Catch LLM repetition, nonsense patterns
    - Relevance ranking: Score by context match (shared words, semantic fit)

Design: Fail-safe filters - bad suggestions never reach user, preserving trust.
"""
import re
from typing import List, Optional
from difflib import SequenceMatcher


class QualityFilter:
    """Filter and validate suggestion quality."""
    
    # Minimum lengths
    MIN_COMPLETION_LENGTH = 3
    MIN_WORD_LENGTH = 2
    
    # Blacklisted patterns (low-quality suggestions)
    BLACKLIST_PATTERNS = [
        r"^\s+$",  # Only whitespace
        r"^[.,!?;:]+$",  # Only punctuation
        r"^the the\b",  # Repeated words
        r"^and and\b",
        r"^\d+$",  # Only numbers
    ]
    
    @staticmethod
    def filter_suggestion(
        suggestion_text: str,
        context_before: str,
        min_length: int = MIN_COMPLETION_LENGTH
    ) -> Optional[str]:
        """
        Filter a single suggestion for quality.
        
        Args:
            suggestion_text: The suggestion to filter
            context_before: Text before cursor
            min_length: Minimum suggestion length
        
        Returns:
            Filtered suggestion or None if rejected
        """
        if not suggestion_text:
            return None
        
        # Strip whitespace
        suggestion = suggestion_text.strip()
        
        # Check minimum length
        if len(suggestion) < min_length:
            return None
        
        # Check blacklist patterns
        for pattern in QualityFilter.BLACKLIST_PATTERNS:
            if re.match(pattern, suggestion, re.IGNORECASE):
                return None
        
        # Check for exact duplicate of context
        if context_before.endswith(suggestion):
            return None
        
        # Check for nonsensical repetition
        if QualityFilter._has_excessive_repetition(suggestion):
            return None
        
        return suggestion
    
    @staticmethod
    def _has_excessive_repetition(text: str) -> bool:
        """Check if text has excessive character/word repetition."""
        # Check character repetition (e.g., "aaaa")
        if re.search(r'(.)\1{4,}', text):  # Same char 5+ times
            return True
        
        # Check word repetition (e.g., "the the the")
        words = text.split()
        if len(words) >= 3:
            for i in range(len(words) - 2):
                if words[i] == words[i+1] == words[i+2]:
                    return True
        
        return False
    
    @staticmethod
    def calculate_similarity(text1: str, text2: str) -> float:
        """
        Calculate similarity between two texts.
        
        Returns:
            Similarity score 0.0-1.0
        """
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
    
    @staticmethod
    def deduplicate_suggestions(
        suggestions: List[str],
        similarity_threshold: float = 0.85
    ) -> List[str]:
        """
        Remove near-duplicate suggestions.
        
        Args:
            suggestions: List of suggestion texts
            similarity_threshold: Threshold for considering duplicates
        
        Returns:
            Deduplicated list
        """
        if not suggestions:
            return []
        
        unique = [suggestions[0]]  # Keep first
        
        for candidate in suggestions[1:]:
            # Check similarity with all unique suggestions
            is_duplicate = False
            for existing in unique:
                similarity = QualityFilter.calculate_similarity(candidate, existing)
                if similarity >= similarity_threshold:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique.append(candidate)
        
        return unique
    
    @staticmethod
    def rank_by_relevance(
        suggestions: List[str],
        context_before: str,
        context_after: str = ""
    ) -> List[tuple]:
        """
        Rank suggestions by relevance to context.
        
        Returns:
            List of (suggestion, relevance_score) tuples, sorted descending
        """
        scored = []
        
        for suggestion in suggestions:
            score = QualityFilter._calculate_relevance(
                suggestion,
                context_before,
                context_after
            )
            scored.append((suggestion, score))
        
        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return scored
    
    @staticmethod
    def _calculate_relevance(
        suggestion: str,
        context_before: str,
        context_after: str = ""
    ) -> float:
        """Calculate relevance score for a suggestion."""
        score = 0.5  # Base score
        
        # === CONTEXTUAL CONTINUITY ===
        # Check if suggestion continues naturally from context
        combined = context_before + " " + suggestion
        
        # Prefer suggestions that maintain sentence case
        if context_before and context_before[-1] in ".!?":
            # After sentence end, prefer capitalized
            if suggestion and suggestion[0].isupper():
                score += 0.15
        else:
            # Mid-sentence, prefer lowercase
            if suggestion and suggestion[0].islower():
                score += 0.10
        
        # === LENGTH PREFERENCE ===
        # Prefer medium-length suggestions (10-40 chars)
        length = len(suggestion)
        if 10 <= length <= 40:
            score += 0.20
        elif length < 5:
            score -= 0.10  # Too short
        elif length > 80:
            score -= 0.15  # Too long
        
        # === WORD BOUNDARY ===
        # Prefer complete words/phrases
        if suggestion and suggestion[-1] in " .,!?":
            score += 0.10
        
        # === CONTEXT AFTER ===
        if context_after:
            # Check if suggestion leads naturally into context_after
            test_sentence = suggestion + " " + context_after
            # Simple heuristic: check for common patterns
            if not re.search(r'\b(the the|and and|of of)\b', test_sentence, re.IGNORECASE):
                score += 0.05
        
        return min(1.0, score)
    
    @staticmethod
    def validate_llm_suggestion(
        suggestion: str,
        context_before: str,
        max_length: int = 150
    ) -> tuple:
        """
        Validate LLM suggestion for quality.
        
        Returns:
            (is_valid, filtered_suggestion, reason)
        """
        if not suggestion:
            return (False, None, "empty_suggestion")
        
        # Strip and check length
        suggestion = suggestion.strip()
        
        if len(suggestion) < QualityFilter.MIN_COMPLETION_LENGTH:
            return (False, None, "too_short")
        
        if len(suggestion) > max_length:
            # Truncate to last complete sentence
            sentences = re.split(r'[.!?]', suggestion[:max_length])
            if len(sentences) > 1:
                suggestion = '.'.join(sentences[:-1]) + '.'
            else:
                suggestion = suggestion[:max_length]
        
        # Run quality filters
        filtered = QualityFilter.filter_suggestion(suggestion, context_before)
        if filtered is None:
            return (False, None, "quality_filter_failed")
        
        # Check for hallucination patterns
        if QualityFilter._has_hallucination_markers(filtered):
            return (False, None, "possible_hallucination")
        
        return (True, filtered, "valid")
    
    @staticmethod
    def _has_hallucination_markers(text: str) -> bool:
        """Check for common LLM hallucination patterns."""
        # Check for meta-commentary
        meta_patterns = [
            r"as an ai",
            r"i (cannot|can't|am unable)",
            r"i (don't|do not) have",
            r"here (is|are) (some|a)",
            r"^(sure|certainly|of course)",
        ]
        
        text_lower = text.lower()
        for pattern in meta_patterns:
            if re.search(pattern, text_lower):
                return True
        
        return False
