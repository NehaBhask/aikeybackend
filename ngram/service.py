"""
N-gram service - business logic.
"""
import time
from typing import List, Tuple, Optional
from pathlib import Path
from loguru import logger

from config import get_settings
from .model import NGramModel

settings = get_settings()


class NGramService:
    """N-gram suggestion service."""
    
    def __init__(self):
        self.model_path = settings.NGRAM_MODEL_PATH
        self.model: Optional[NGramModel] = None
        self.latency_target_ms = settings.NGRAM_LATENCY_TARGET_MS
        
        # Load or create model
        self._load_or_create_model()
    
    def _load_or_create_model(self):
        """Load model from disk or create default."""
        try:
            if Path(self.model_path).exists():
                self.model = NGramModel.load(self.model_path)
                stats = self.model.get_stats()
                logger.info(f"✅ N-gram model loaded: {stats}")
            else:
                logger.warning(f"Model file not found: {self.model_path}")
                logger.info("Creating default N-gram model...")
                self.model = NGramModel.create_default()
                self.save_model()
        
        except Exception as e:
            logger.error(f"Failed to load N-gram model: {e}")
            logger.info("Creating new model...")
            self.model = NGramModel.create_default()
    
    def get_suggestions(
        self,
        text_before: str,
        max_suggestions: int = 3
    ) -> Tuple[List[Tuple[str, float]], int]:
        """
        Get N-gram suggestions.
        
        Returns:
            (suggestions, latency_ms)
            suggestions: List of (word, confidence) tuples
        """
        start_time = time.time()
        
        # Tokenize and get context
        words = self.model.tokenize(text_before)
        
        if not words:
            return ([], 0)
        
        # Get predictions
        predictions = self.model.predict(words, max_suggestions)
        
        # Calculate latency
        latency_ms = int((time.time() - start_time) * 1000)
        
        logger.debug(
            f"N-gram suggestions: {len(predictions)} in {latency_ms}ms "
            f"(target: {self.latency_target_ms}ms)"
        )
        
        return (predictions, latency_ms)
    
    def train_from_text(self, text: str):
        """
        Train model from user text.
        Incremental training.
        """
        if not text or len(text.strip()) < 10:
            return  # Too short
        
        try:
            self.model.train(text)
            logger.debug(f"N-gram model trained on {len(text)} chars")
        
        except Exception as e:
            logger.error(f"N-gram training error: {e}")
    
    def save_model(self):
        """Save model to disk."""
        try:
            self.model.save(self.model_path)
        except Exception as e:
            logger.error(f"Failed to save N-gram model: {e}")
    
    def get_stats(self) -> dict:
        """Get model statistics."""
        if not self.model:
            return {"error": "Model not loaded"}
        
        stats = self.model.get_stats()
        stats["model_path"] = str(self.model_path)
        stats["latency_target_ms"] = self.latency_target_ms
        
        return stats
    
    def reset_model(self):
        """Reset to default model."""
        logger.info("Resetting N-gram model to default...")
        self.model = NGramModel.create_default()
        self.save_model()


# Global singleton
_ngram_service = None


def get_ngram_service() -> NGramService:
    """Get N-gram service singleton."""
    global _ngram_service
    if _ngram_service is None:
        _ngram_service = NGramService()
    return _ngram_service
