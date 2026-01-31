"""
Text similarity and matching utilities.
"""
import re
from typing import List, Set
from collections import Counter
import math
from difflib import SequenceMatcher


class TextSimilarity:
    """Text similarity calculations."""
    
    @staticmethod
    def jaccard_similarity(text1: str, text2: str) -> float:
        """
        Calculate Jaccard similarity between two texts.
        
        Jaccard = |A ∩ B| / |A ∪ B|
        
        Returns:
            Similarity score 0.0-1.0
        """
        if not text1 or not text2:
            return 0.0
        
        # Tokenize into words
        words1 = set(TextSimilarity._tokenize(text1))
        words2 = set(TextSimilarity._tokenize(text2))
        
        if not words1 or not words2:
            return 0.0
        
        # Calculate Jaccard
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def cosine_similarity(text1: str, text2: str) -> float:
        """
        Calculate cosine similarity between two texts using TF.
        
        Returns:
            Similarity score 0.0-1.0
        """
        if not text1 or not text2:
            return 0.0
        
        # Get TF vectors
        vec1 = Counter(TextSimilarity._tokenize(text1))
        vec2 = Counter(TextSimilarity._tokenize(text2))
        
        # Get intersection of words
        common_words = set(vec1.keys()) & set(vec2.keys())
        
        if not common_words:
            return 0.0
        
        # Calculate dot product
        dot_product = sum(vec1[word] * vec2[word] for word in common_words)
        
        # Calculate magnitudes
        magnitude1 = math.sqrt(sum(count**2 for count in vec1.values()))
        magnitude2 = math.sqrt(sum(count**2 for count in vec2.values()))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        # Cosine similarity
        return dot_product / (magnitude1 * magnitude2)
    
    @staticmethod
    def levenshtein_similarity(text1: str, text2: str) -> float:
        """
        Calculate normalized Levenshtein (edit distance) similarity.
        
        Uses difflib's SequenceMatcher which implements 
        Ratcliff/Obershelp algorithm (similar to Levenshtein).
        
        Returns:
            Similarity score 0.0-1.0
        """
        return SequenceMatcher(None, text1, text2).ratio()
    
    @staticmethod
    def combined_similarity(
        text1: str,
        text2: str,
        weights: dict = None
    ) -> float:
        """
        Calculate combined similarity using multiple metrics.
        
        Args:
            text1, text2: Texts to compare
            weights: Optional weights for each metric
                     Default: {"jaccard": 0.3, "cosine": 0.4, "levenshtein": 0.3}
        
        Returns:
            Weighted average similarity 0.0-1.0
        """
        if weights is None:
            weights = {
                "jaccard": 0.3,
                "cosine": 0.4,
                "levenshtein": 0.3
            }
        
        scores = {
            "jaccard": TextSimilarity.jaccard_similarity(text1, text2),
            "cosine": TextSimilarity.cosine_similarity(text1, text2),
            "levenshtein": TextSimilarity.levenshtein_similarity(text1, text2),
        }
        
        # Weighted average
        total_weight = sum(weights.values())
        if total_weight == 0:
            return 0.0
        
        weighted_sum = sum(
            scores[metric] * weight
            for metric, weight in weights.items()
        )
        
        return weighted_sum / total_weight
    
    @staticmethod
    def find_most_similar(
        query: str,
        candidates: List[str],
        threshold: float = 0.0,
        metric: str = "combined"
    ) -> List[tuple]:
        """
        Find most similar candidates to query.
        
        Args:
            query: Query text
            candidates: List of candidate texts
            threshold: Minimum similarity threshold (0.0-1.0)
            metric: Similarity metric to use
                    Options: "jaccard", "cosine", "levenshtein", "combined"
        
        Returns:
            List of (candidate, score) tuples, sorted by score descending
        """
        # Select metric function
        metric_funcs = {
            "jaccard": TextSimilarity.jaccard_similarity,
            "cosine": TextSimilarity.cosine_similarity,
            "levenshtein": TextSimilarity.levenshtein_similarity,
            "combined": TextSimilarity.combined_similarity,
        }
        
        similarity_func = metric_funcs.get(metric, TextSimilarity.combined_similarity)
        
        # Calculate similarities
        scored = []
        for candidate in candidates:
            score = similarity_func(query, candidate)
            if score >= threshold:
                scored.append((candidate, score))
        
        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return scored
    
    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """
        Tokenize text into words.
        
        Filters:
        - Lowercases
        - Removes punctuation
        - Filters words < 3 characters
        """
        # Extract words
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Filter short words
        return [w for w in words if len(w) >= 3]


class FuzzyMatcher:
    """Fuzzy string matching utilities."""
    
    @staticmethod
    def fuzzy_match(
        query: str,
        target: str,
        threshold: float = 0.7
    ) -> bool:
        """
        Check if query fuzzy matches target.
        
        Args:
            query: Query string
            target: Target string to match against
            threshold: Minimum similarity for match (0.0-1.0)
        
        Returns:
            True if similarity >= threshold
        """
        similarity = TextSimilarity.levenshtein_similarity(query, target)
        return similarity >= threshold
    
    @staticmethod
    def fuzzy_search(
        query: str,
        items: List[str],
        threshold: float = 0.6,
        limit: int = 10
    ) -> List[tuple]:
        """
        Fuzzy search for query in list of items.
        
        Args:
            query: Search query
            items: List of items to search
            threshold: Minimum similarity threshold
            limit: Maximum results to return
        
        Returns:
            List of (item, score) tuples, sorted by score
        """
        results = TextSimilarity.find_most_similar(
            query=query,
            candidates=items,
            threshold=threshold,
            metric="levenshtein"
        )
        
        return results[:limit]
