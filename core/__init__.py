"""Core package initialization."""
from .dependencies import DatabaseDep, CurrentUser, get_current_user
from .exceptions import (
    AIKeyboardException,
    AuthenticationError,
    DatabaseError,
    LLMError,
    STMError,
    credentials_exception,
    not_found_exception,
    bad_request_exception,
)
from .middleware import setup_middleware

__all__ = [
    "DatabaseDep",
    "CurrentUser",
    "get_current_user",
    "AIKeyboardException",
    "AuthenticationError",
    "DatabaseError",
    "LLMError",
    "STMError",
    "credentials_exception",
    "not_found_exception",
    "bad_request_exception",
    "setup_middleware",
]
