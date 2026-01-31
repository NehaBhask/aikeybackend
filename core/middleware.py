"""
Request/Response Middleware - CORS, Logging, and Error Handling.

This module configures the FastAPI middleware stack that processes
every HTTP request/response. Middleware runs in layers (onion model):
    
    Request Flow:
        Client → MetricsMiddleware → CORS → RequestLogging → Route Handler
    
    Response Flow:
        Route Handler → RequestLogging → CORS → MetricsMiddleware → Client

Why Middleware:
    - Cross-cutting concerns: Apply logic to ALL routes without duplication
    - Request/response modification: Add headers, log requests, etc.
    - Error handling: Catch and format exceptions consistently
    - Security: CORS, authentication, rate limiting

Middleware Layers (execution order):
    1. MetricsMiddleware (analytics/middleware.py) - Performance tracking
    2. CORSMiddleware (FastAPI built-in) - Cross-origin requests
    3. RequestLoggingMiddleware (this file) - Request/response logging
    4. GlobalExceptionHandler (this file) - Catch unhandled errors

Design Decisions:
    - CORS first: Reject invalid origins before processing expensive logic
    - Logging second: Log all requests including those rejected by CORS
    - Errors last: Catch exceptions from any middleware or route
    
    Why not rate limiting middleware?
        - Not implemented yet (future enhancement)
        - Would go between CORS and logging (reject before expensive ops)

Dependencies:
    - FastAPI: Middleware framework
    - loguru: Structured logging
    - config: CORS origins, debug mode
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from config import get_settings
import time


settings = get_settings()


def setup_middleware(app: FastAPI):
    """
    Configure all middleware layers for the application.
    
    Middleware is registered in REVERSE order of execution:
        - First registered = innermost layer (closest to route)
        - Last registered = outermost layer (first to process request)
    
    This function is called during app initialization (main.py)
    before any routes are registered.
    
    Args:
        app: FastAPI application instance
    
    Design Note:
        We use a setup function instead of registering middleware directly
        in main.py to keep middleware configuration in one place and
        make testing easier (can mock settings).
    """
    
    # ===== LAYER 1: CORS (Outermost) =====
    # Allow cross-origin requests from browser extensions and dev servers
    # Why outermost: Reject invalid origins BEFORE expensive processing
    app.add_middleware(
        CORSMiddleware,
        
        # Allow requests from these origins (browsers enforce this)
        # chrome-extension://* = any Chrome extension ID
        # localhost:* = development servers (React, Vite, etc.)
        allow_origins=settings.CORS_ORIGINS,
        
        # Allow credentials (cookies, authorization headers)
        # Required for: JWT Bearer tokens, session cookies
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        
        # Allow all HTTP methods (GET, POST, PUT, DELETE, etc.)
        # Could restrict to specific methods for security, but we need all for REST API
        allow_methods=["*"],
        
        # Allow all headers (Content-Type, Authorization, etc.)
        # Could restrict, but our API needs custom headers for metadata
        allow_headers=["*"],
    )
    
    # ===== LAYER 2: REQUEST LOGGING =====
    # Log every request with timing information
    # Why after CORS: Don't log requests rejected by CORS (noise reduction)
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """
        Log every HTTP request with latency measurement.
        
        This middleware wraps the route handler and measures execution time.
        It runs for EVERY request, even those that error out.
        
        Logged Information:
            - HTTP method (GET, POST, etc.)
            - URL path (/api/suggestions, etc.)
            - Response status code (200, 404, 500, etc.)
            - Processing time in milliseconds
        
        Performance Impact:
            - ~0.01ms overhead (time.time() calls)
            - Negligible compared to route processing
        
        Design Note:
            We log AFTER the response is generated so we can include
            the status code and processing time. This means errors
            are logged by the exception handler, not here.
        """
        # Record start time (monotonic clock for accuracy)
        start_time = time.time()
        
        # Pass request to next middleware/route handler
        # This is where the actual route logic runs
        response = await call_next(request)
        
        # Calculate processing time in milliseconds
        process_time = (time.time() - start_time) * 1000  # Convert to ms
        
        # Log request details (structured log for easy parsing)
        logger.info(
            f"{request.method} {request.url.path} - "
            f"Status: {response.status_code} - "
            f"Time: {process_time:.2f}ms"
        )
        
        # Add custom header for debugging (visible in browser DevTools)
        # Frontend can use this to track slow requests
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
    
    # ===== LAYER 3: GLOBAL EXCEPTION HANDLER =====
    # Catch any unhandled exceptions and return formatted JSON response
    # Why innermost: Last line of defense before request fails
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """
        Handle any unhandled exceptions from routes or middleware.
        
        This catches exceptions that escaped the route handler and
        converts them to a consistent JSON error response.
        
        Why needed:
            - Without this, FastAPI returns HTML error pages
            - Our API clients expect JSON, not HTML
            - Prevents leaking internal error details to client
        
        Security Note:
            - In production (DEBUG=False), we hide exception details
            - In development (DEBUG=True), we show full error for debugging
            - Stack traces are always logged server-side via exc_info=True
        
        Args:
            request: The HTTP request that caused the error
            exc: The exception that was raised
        
        Returns:
            JSONResponse: Formatted error with status 500
        
        Design Decision:
            Why 500 for all exceptions?
                - This handler only catches UNEXPECTED errors
                - Expected errors (404, 401, etc.) use HTTPException
                - HTTPException is handled by FastAPI's default handler
        """
        # Log full error with stack trace (for debugging)
        # exc_info=True includes the full traceback in logs
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        
        # Return consistent JSON error response
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
                
                # Security: Only show error details in debug mode
                # Production: detail=None (hidden)
                # Development: detail="ValueError: invalid input" (helpful)
                "detail": str(exc) if settings.DEBUG else None
            }
        )
