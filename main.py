"""
AI Keyboard Backend - Main FastAPI Application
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
from intelligence import intelligence_router
from feedback import feedback_router
from voice import voice_router
from analytics import analytics_router, MetricsMiddleware


# Configure logger
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO"
)


settings = get_settings()
features = get_features()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("🚀 Starting AI Keyboard Backend...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug Mode: {settings.DEBUG}")
    
    # Connect to database
    await Database.connect_db()
    
    # Start STM backup service
    backup_service = get_backup_service()
    await backup_service.restore_from_disk()  # Restore from crash
    await backup_service.start()  # Start background backup
    
    logger.info("✅ Backend ready!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await backup_service.stop()
    await Database.close_db()


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)


# Setup middleware
setup_middleware(app)

# Add metrics middleware for analytics
app.add_middleware(MetricsMiddleware)

# Include routers
app.include_router(auth_router)
app.include_router(stm_router)
app.include_router(llm_router)
app.include_router(ngram_router)
app.include_router(intelligence_router)
app.include_router(feedback_router)
app.include_router(voice_router)
app.include_router(analytics_router)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return JSONResponse({
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database": "connected",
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
    """API information."""
    return JSONResponse({
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs" if settings.DEBUG else "disabled",
        "health": "/health"
    })


# WebSocket endpoint (placeholder)
if settings.WEBSOCKET_ENABLED:
    from fastapi import WebSocket, WebSocketDisconnect
    
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        """WebSocket for real-time suggestions."""
        await websocket.accept()
        try:
            while True:
                data = await websocket.receive_text()
                # TODO: Handle suggestion requests
                await websocket.send_json({
                    "type": "pong",
                    "message": f"Received: {data}"
                })
        except WebSocketDisconnect:
            logger.info("WebSocket client disconnected")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
