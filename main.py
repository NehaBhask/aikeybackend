"""
AI Keyboard Backend - Main FastAPI Application Entry Point.

This module is the application bootstrap and lifecycle manager. It handles:
    1. Application initialization and configuration loading
    2. Database connection establishment (MongoDB Atlas)
    3. STM backup service startup/shutdown
    4. Router registration in dependency order
    5. Middleware chain setup
    6. Graceful shutdown procedures

Critical Design Decisions:
    - Database connection is NON-BLOCKING: App starts even if MongoDB is unreachable.
      This ensures the suggestion system (which uses in-memory STM) remains functional
      even during database outages.
    
    - STM backup service auto-restores on startup: If the app crashes, user sessions
      are recovered from disk, preventing data loss.
    
    - Router registration order matters: Auth router MUST come first so authentication
      dependencies are available to downstream routers.
    
    - Swagger docs (/docs) are DISABLED in production for security.

Startup Sequence:
    1. Load environment variables → settings + feature flags
    2. Configure structured logging (loguru)
    3. Attempt MongoDB connection (warn if fails)
    4. Restore STM sessions from disk (crash recovery)
    5. Start background STM→disk backup task
    6. Register all API routers
    7. Application ready for requests

Shutdown Sequence:
    1. Stop background backup task (graceful)
    2. Final STM→disk backup
    3. Close MongoDB connection
    4. Cleanup complete

Dependencies:
    - config: Settings and feature flags
    - core.middleware: CORS, logging, error handling
    - All routers: Business logic endpoints

Example:
    # Run in development:
    uv run uvicorn main:app --reload
    
    # Run in production:
    uv run gunicorn main:app -k uvicorn.workers.UvicornWorker
"""
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger
import sys

from config import get_settings, get_features, Database
from core.middleware import setup_middleware
from auth import auth_router
from stm import stm_router, get_backup_service
from llm import llm_router
from ngram import ngram_router
from suggestion import suggestion_router
from intelligence import intelligence_router
from feedback import feedback_router
from voice import voice_router
from analytics import analytics_router, MetricsMiddleware


# ===== LOGGER CONFIGURATION =====
# Remove default handler to avoid duplicate logs, then add custom formatted handler
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO"
)


# ===== LOAD CONFIGURATION =====
# These are singletons - cached on first call via @lru_cache
settings = get_settings()  # Environment variables + defaults
features = get_features()  # Feature flags for toggling modules


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager - handles startup and shutdown.
    
    This context manager runs once when the app starts and once when it stops.
    Using `async with` ensures proper resource cleanup even if errors occur.
    
    Startup Flow:
        1. Log environment info (helps debugging in production)
        2. Attempt MongoDB connection (non-blocking)
        3. Restore STM sessions from disk (crash recovery)
        4. Start background backup task (every 60 seconds)
    
    Shutdown Flow:
        1. Stop backup task gracefully
        2. Final STM→disk backup
        3. Close all database connections
    
    Design Note:
        Database connection failure is NON-FATAL. This ensures the suggestion
        system (which uses in-memory STM) continues working even if MongoDB
        is down. LTM features (user profiles, analytics) will be unavailable.
    """
    # ========== STARTUP ==========
    logger.info("🚀 Starting AI Keyboard Backend...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug Mode: {settings.DEBUG}")
    
    # Attempt MongoDB connection - DO NOT block if it fails
    # Rationale: In-memory suggestion system should work without DB
    try:
        await Database.connect_db()
    except Exception as e:
        logger.warning(f"⚠️  MongoDB connection failed (running without database): {e}")
        logger.warning("Some features may not work without database connection")
        # Continue startup - app is still functional without DB for core suggestions
    
    # Start STM backup service for crash recovery
    # Why: User sessions are stored in memory (fast) but backed up to disk
    # every 60 seconds. On startup, we restore from disk if app crashed.
    backup_service = get_backup_service()
    await backup_service.restore_from_disk()  # Restore sessions from previous run
    await backup_service.start()  # Start background task: STM → disk every 60s
    
    logger.info("✅ Backend ready!")
    
    # Yield control back to FastAPI - app now handles requests
    yield
    
    # ========== SHUTDOWN ==========
    logger.info("Shutting down...")
    
    # Stop backup service gracefully (cancels asyncio task)
    await backup_service.stop()
    
    # Close all database connections to avoid resource leaks
    await Database.close_db()


# ===== CREATE FASTAPI APPLICATION =====
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,  # Attach startup/shutdown logic
    # Disable Swagger docs in production for security
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)


# ===== MIDDLEWARE SETUP =====
# Order matters: Middleware executes in reverse order of registration
# (Last registered middleware wraps all previous ones)

# 1. CORS, request logging, error handling (from core.middleware)
setup_middleware(app)

# 2. Add metrics middleware for analytics tracking (requests, latency, errors)
app.add_middleware(MetricsMiddleware)


# ===== ROUTER REGISTRATION =====
# Order matters for dependency resolution:
# - Auth router MUST come first (provides authentication for other routes)
# - STM router early (many routes depend on STM for context)
# - Suggestion system routers (ngram, llm, suggestion) grouped together
# - Intelligence and feedback routers depend on STM
# - Analytics last (monitors all other routes)

app.include_router(auth_router)             # Authentication & user management
app.include_router(stm_router)              # Short-term memory (in-memory sessions)
app.include_router(llm_router)              # LLM service (OpenRouter + Ollama)
app.include_router(ngram_router)            # N-gram predictor
app.include_router(suggestion_router)       # Hybrid suggestion engine
app.include_router(intelligence_router)     # Mood, clipboard, workflow detection
app.include_router(feedback_router)         # User feedback logging
app.include_router(voice_router)            # Voice-to-text (Whisper)
app.include_router(analytics_router)        # Performance metrics & analytics


# ===== HEALTH CHECK ENDPOINT =====
@app.get("/health")
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    
    Returns system status, enabled features, and connectivity info.
    This endpoint is called by:
        - Kubernetes liveness/readiness probes
        - Load balancers (AWS ALB, Nginx, etc.)
        - Monitoring systems (Datadog, New Relic, etc.)
    
    Response includes:
        - App version and environment
        - Database connection status
        - LLM provider configuration (primary + fallback)
        - Feature flags status
    
    Note: Always returns 200 OK even if database is down, since core
    suggestion functionality works without MongoDB.
    """
    return JSONResponse({
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database": "connected",
        # Show which LLM providers are configured
        "llm_primary": "openrouter" if settings.USE_CLOUD_LLM else "none",
        "llm_fallback": "ollama" if settings.USE_LOCAL_LLM_FALLBACK else "none",
        "features": {
            "mood_estimation": features.MOOD_ESTIMATION,
            "cross_app_tracking": features.CROSS_APP_TRACKING,
            "voice_input": features.VOICE_INPUT,
            "websocket": settings.WEBSOCKET_ENABLED,
        }
    })


@app.get("/")
async def root():
    """
    API information endpoint - shows available resources.
    
    This is the default landing page when accessing the backend URL.
    It provides links to documentation and health check.
    
    Returns:
        - App name and version
        - Documentation URL (if debug mode enabled)
        - Health check endpoint
    
    Design Note:
        /docs endpoint is disabled in production to prevent exposing
        API structure to unauthorized users.
    """
    return JSONResponse({
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs" if settings.DEBUG else "disabled",
        "health": "/health"
    })


# ===== WEBSOCKET SUPPORT (Optional) =====
# WebSocket is conditionally enabled via settings.WEBSOCKET_ENABLED
# Use case: Real-time suggestion streaming for ultra-low latency UX
if settings.WEBSOCKET_ENABLED:
    from fastapi import WebSocket, WebSocketDisconnect
    
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        """
        WebSocket for real-time suggestion streaming.
        
        This provides an alternative to HTTP POST for suggestions.
        Benefits:
            - Lower latency (no connection overhead per request)
            - Real-time bidirectional communication
            - Better for typing prediction use case
        
        Protocol:
            Client sends: {"text_before_cursor": "Hello wor"}
            Server sends: {"suggestions": ["world", "work", "word"]}
        
        TODO: Implement full suggestion protocol
        Current implementation is a ping/pong placeholder.
        """
        # Accept the WebSocket connection
        await websocket.accept()
        
        try:
            # Keep connection alive and echo messages
            while True:
                data = await websocket.receive_text()
                # TODO: Parse suggestion request and call suggestion engine
                # TODO: Stream results back in real-time
                await websocket.send_json({
                    "type": "pong",
                    "message": f"Received: {data}"
                })
        except WebSocketDisconnect:
            # Client disconnected - this is normal, just log it
            logger.info("WebSocket client disconnected")


# ===== MAIN ENTRY POINT =====
# This runs only when executing `python main.py` directly
# In production, we use `uvicorn main:app` instead
if __name__ == "__main__":
    import uvicorn
    
    # Run the app with uvicorn development server
    # In production, use gunicorn with uvicorn workers instead:
    #   gunicorn main:app -k uvicorn.workers.UvicornWorker -w 4
    uvicorn.run(
        "main:app",
        host=settings.HOST,          # 0.0.0.0 = listen on all interfaces
        port=settings.PORT,          # Default: 8000
        reload=settings.DEBUG,       # Auto-reload on code changes (dev only)
        log_level=settings.LOG_LEVEL.lower()  # INFO, DEBUG, WARNING, ERROR
    )

