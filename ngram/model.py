"""
N-gram model for fast local suggestions.
"""
from typing import List, Dict, Tuple, Optional
from collections import defaultdict, Counter
import pickle
import os
from pathlib import Path
from loguru import logger
import re


class NGramModel:
    """Trigram model for word prediction."""
    
    def __init__(self, n: int = 3):
        """
        Initialize N-gram model.
        
        Args:
            n: N-gram size (default 3 = trigram)
        """
        self.n = n
        # Structure: {(word1, word2): Counter({word3: count})}
        self.model: Dict[Tuple[str, ...], Counter] = defaultdict(Counter)
        self.total_ngrams = 0
    
    def tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into words.
        Simple word-based tokenization.
        """
        # Lowercase and split
        text = text.lower()
        # Remove special characters except apostrophes
        text = re.sub(r"[^\w\s']", ' ', text)
        # Split and filter empty
        words = [w.strip() for w in text.split() if w.strip()]
        return words
    
    def train(self, text: str):
        """
        Train model on text corpus.
        Updates model incrementally.
        """
        words = self.tokenize(text)
        
        if len(words) < self.n:
            return  # Not enough words
        
        # Generate n-grams
        for i in range(len(words) - self.n + 1):
            ngram = tuple(words[i:i+self.n])
            context = ngram[:-1]  # First n-1 words
            next_word = ngram[-1]  # Last word
            
            self.model[context][next_word] += 1
            self.total_ngrams += 1
    
    def predict(
        self,
        context: List[str],
        max_suggestions: int = 3
    ) -> List[Tuple[str, float]]:
        """
        Predict next word(s) given context.
        
        Args:
            context: List of previous words (will use last n-1)
            max_suggestions: Number of suggestions to return
        
        Returns:
            List of (word, probability) tuples, sorted by probability
        """
        # Use last n-1 words as context
        context = context[-(self.n-1):]
        context_tuple = tuple(w.lower() for w in context)
        
        if context_tuple not in self.model:
            return []  # No predictions for unseen context
        
        # Get predictions
        predictions = self.model[context_tuple]
        
        # Calculate probabilities
        total = sum(predictions.values())
        
        # Sort by count (descending) and take top N
        top_predictions = predictions.most_common(max_suggestions)
        
        # Convert to (word, probability)
        results = [
            (word, count / total)
            for word, count in top_predictions
        ]
        
        return results
    
    def get_stats(self) -> Dict:
        """Get model statistics."""
        return {
            "n": self.n,
            "total_ngrams": self.total_ngrams,
            "unique_contexts": len(self.model),
            "vocab_size": len(set(
                word for counter in self.model.values()
                for word in counter.keys()
            ))
        }
    
    def save(self, filepath: str):
        """Save model to disk."""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'wb') as f:
            pickle.dump({
                'n': self.n,
                'model': dict(self.model),  # Convert defaultdict to dict
                'total_ngrams': self.total_ngrams
            }, f)
        
        logger.info(f"N-gram model saved: {filepath}")
    
    @classmethod
    def load(cls, filepath: str) -> 'NGramModel':
        """Load model from disk."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file not found: {filepath}")
        
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        
        model = cls(n=data['n'])
        model.model = defaultdict(Counter, {
            k: Counter(v) for k, v in data['model'].items()
        })
        model.total_ngrams = data['total_ngrams']
        
        logger.info(f"N-gram model loaded: {filepath}")
        return model
    
    @classmethod
    def create_default(cls) -> 'NGramModel':
        """
        Create default model with common English patterns.
        Pre-trained on basic phrases.
        """
        model = cls(n=3)
        
        # Common patterns
        common_texts = [
            "I am going to the store",
            "the quick brown fox jumps over the lazy dog",
            "I would like to thank you for your time",
            "please let me know if you need anything",
            "I will be there in a few minutes",
            "thank you very much for your help",
            "I hope you are doing well",
            "looking forward to hearing from you",
            "have a great day ahead",
            "please feel free to contact me",
            "I am writing to inform you",
            "as discussed in our meeting",
            "according to the latest report",
            "in order to complete the task",
            "we need to discuss the project",
            "the meeting is scheduled for tomorrow",
            "I will send you the details",
            "please review the attached document",
            "let me know your thoughts on this",
            "I appreciate your quick response"
        ] * 10  # Repeat to build frequency
        
        for text in common_texts:
            model.train(text)
        
        logger.info("Default N-gram model created")
        return model
