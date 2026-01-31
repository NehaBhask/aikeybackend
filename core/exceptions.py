"""
Custom Exceptions - Application-Specific Error Types.

This module defines custom exception classes for different error categories
and provides helper functions for common HTTP exceptions.

Why Custom Exceptions:
    - Type safety: Catch specific errors (AuthenticationError vs DatabaseError)
    - Error context: Include additional metadata (user_id, operation, etc.)
    - Centralized handling: Map exceptions to HTTP status codes in one place
    - Debugging: Clear exception names make logs easier to understand

Exception Hierarchy:
    AIKeyboardException (base)
    ├── AuthenticationError  (401 errors - invalid credentials, expired tokens)
    ├── DatabaseError        (500 errors - MongoDB connection failed, query timeout)
    ├── LLMError             (503 errors - OpenRouter down, Ollama unavailable)
    └── STMError             (500 errors - Encryption failed, disk full)

Usage:
    # Raise custom exception:
    if not user:
        raise AuthenticationError("User not found")
    
    # Raise HTTP exception (FastAPI auto-converts to JSON):
    if not document:
        raise not_found_exception("Document")
    
    # Catch and handle:
    try:
        result = await llm_service.complete(prompt)
    except LLMError as e:
        logger.error(f"LLM failed: {e}")
        # Fallback to N-gram
        result = ngram_service.predict(text)

Design Decisions:
    - HTTP exceptions are functions, not classes
      Why: Return configured HTTPException instances (cleaner syntax)
    
    - Custom exceptions inherit from AIKeyboardException
      Why: Catch all app errors with `except AIKeyboardException`
    
    - HTTP exceptions separated from custom exceptions
      Why: Different purposes (API responses vs internal errors)
"""
from fastapi import HTTPException, status


# ===== CUSTOM EXCEPTION BASE CLASS =====
class AIKeyboardException(Exception):
    """
    Base exception for all AI Keyboard errors.
    
    All custom exceptions inherit from this class, allowing:
        - Catch all app errors: `except AIKeyboardException`
        - Distinguish from Python built-ins: `isinstance(e, AIKeyboardException)`
        - Future enhancement: Add context attributes (user_id, request_id, etc.)
    
    Usage:
        try:
            risky_operation()
        except AIKeyboardException as e:
            # Handle any app error
            logger.error(f"App error: {e}")
        except Exception as e:
            # Handle unexpected Python errors
            logger.critical(f"Unexpected error: {e}")
    
    Design Note:
        Currently just passes through to Exception, but we can add:
            - Automatic logging
            - Error tracking (Sentry, Datadog)
            - Context attributes (user_id, request_id)
    """
    pass


# ===== AUTHENTICATION ERRORS =====
class AuthenticationError(AIKeyboardException):
    """
    Authentication failed - invalid credentials or unauthorized access.
    
    Raised when:
        - Invalid username/password
        - Expired or invalid JWT token
        - Missing required authorization
        - User account disabled/locked
    
    HTTP Status: 401 Unauthorized
    
    Example:
        if not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid password")
    
    Design Note:
        Use this for authentication (who are you?)
        Use HTTPException 403 for authorization (what can you do?)
    """
    pass


# ===== DATABASE ERRORS =====
class DatabaseError(AIKeyboardException):
    """
    Database operation failed - connection, query, or consistency error.
    
    Raised when:
        - MongoDB connection lost
        - Query timeout (slow network, large dataset)
        - Duplicate key violation
        - Transaction rollback
    
    HTTP Status: 500 Internal Server Error (or 503 Service Unavailable)
    
    Example:
        try:
            await db.users.insert_one(user_doc)
        except DuplicateKeyError:
            raise DatabaseError("Email already exists")
    
    Design Note:
        Most database errors are transient (network issues).
        Consider retry logic before raising to user.
    """
    pass


# ===== LLM SERVICE ERRORS =====
class LLMError(AIKeyboardException):
    """
    LLM API call failed - network, rate limit, or provider error.
    
    Raised when:
        - OpenRouter API down (503)
        - Rate limit exceeded (429)
        - Invalid API key (401)
        - Ollama not running (connection refused)
        - Request timeout
    
    HTTP Status: 503 Service Unavailable (temporary) or 500 (permanent)
    
    Example:
        try:
            response = await openrouter_client.complete(prompt)
        except httpx.TimeoutException:
            raise LLMError("OpenRouter timeout - falling back to Ollama")
    
    Design Note:
        Always have fallback strategy:
            - OpenRouter fails → try Ollama
            - Both fail → use N-gram only
            - Never return error to user if possible
    """
    pass


# ===== STM (Short-Term Memory) ERRORS =====
class STMError(AIKeyboardException):
    """
    STM operation failed - encryption, disk I/O, or size limit error.
    
    Raised when:
        - Encryption key invalid (Fernet error)
        - Disk full (backup write failed)
        - STM size exceeded limit (>10MB)
        - Corrupted backup file (restore failed)
    
    HTTP Status: 500 Internal Server Error
    
    Example:
        if stm_size > settings.MAX_STM_SIZE_MB * 1024 * 1024:
            raise STMError(f"STM size limit exceeded: {stm_size} bytes")
    
    Design Note:
        STM is critical for suggestion quality. If STM fails:
            - Log error prominently
            - Clear corrupted data
            - Reinitialize with empty state
            - Continue serving suggestions (degraded but functional)
    """
    pass


# ===== HTTP EXCEPTION HELPERS =====
# These return HTTPException instances for common error scenarios
# FastAPI automatically converts them to JSON responses

def credentials_exception():
    """
    Return 401 Unauthorized exception for invalid credentials.
    
    Use when:
        - JWT token invalid or expired
        - Authorization header missing
        - Token signature verification failed
    
    Returns:
        HTTPException: 401 with WWW-Authenticate header
    
    Design Note:
        WWW-Authenticate header tells client to retry with Bearer token.
        This is HTTP standard for protected resources.
    """
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        
        # WWW-Authenticate header signals authentication scheme
        # "Bearer" = expect JWT token in Authorization header
        headers={"WWW-Authenticate": "Bearer"},
    )


def not_found_exception(resource: str = "Resource"):
    """
    Return 404 Not Found exception for missing resources.
    
    Use when:
        - Document not found in database
        - User ID doesn't exist
        - File not found on disk
    
    Args:
        resource: Name of missing resource (e.g., "User", "Document", "File")
    
    Returns:
        HTTPException: 404 with descriptive message
    
    Example:
        user = await db.users.find_one({"_id": user_id})
        if not user:
            raise not_found_exception("User")
    
    Design Note:
        Parameterized resource name makes error messages clearer:
            - "User not found" (specific)
            - "Resource not found" (generic fallback)
    """
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"{resource} not found"
    )


def bad_request_exception(detail: str):
    """
    Return 400 Bad Request exception for invalid input.
    
    Use when:
        - Request body fails validation
        - Query parameters out of range
        - Invalid data format
        - Business rule violation
    
    Args:
        detail: Specific error message explaining what's wrong
    
    Returns:
        HTTPException: 400 with error details
    
    Example:
        if len(password) < 8:
            raise bad_request_exception("Password must be at least 8 characters")
    
    Design Note:
        Be specific in error messages to help client fix the issue:
            - "Invalid email format" (helpful)
            - "Invalid input" (not helpful)
    """
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=detail
    )
