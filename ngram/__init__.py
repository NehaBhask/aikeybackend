"""N-gram package initialization."""
from .router import router as ngram_router
from .service import get_ngram_service, NGramService
from .model import NGramModel

__all__ = [
    "ngram_router",
    "get_ngram_service",
    "NGramService",
    "NGramModel",
]
