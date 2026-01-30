"""
Custom exceptions for the application.
"""
from fastapi import HTTPException, status


class AIKeyboardException(Exception):
    """Base exception for AI Keyboard."""
    pass


class AuthenticationError(AIKeyboardException):
    """Authentication failed."""
    pass


class DatabaseError(AIKeyboardException):
    """Database operation failed."""
    pass


class LLMError(AIKeyboardException):
    """LLM API error."""
    pass


class STMError(AIKeyboardException):
    """STM storage error."""
    pass


# HTTP Exceptions
def credentials_exception():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def not_found_exception(resource: str = "Resource"):
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"{resource} not found"
    )


def bad_request_exception(detail: str):
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=detail
    )
