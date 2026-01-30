"""
Metrics middleware for automatic request tracking.
"""
import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger

from .collector import MetricsCollector


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to automatically track request metrics."""
    
    def __init__(self, app):
        super().__init__(app)
        self.collector = MetricsCollector()
    
    async def dispatch(self, request: Request, call_next):
        """Process request and record metrics."""
        
        # Skip metrics for certain paths
        skip_paths = ["/docs", "/redoc", "/openapi.json", "/health"]
        if any(request.url.path.startswith(path) for path in skip_paths):
            return await call_next(request)
        
        # Record start time
        start_time = time.time()
        
        # Get user ID if authenticated
        user_id = None
        if hasattr(request.state, "user_id"):
            user_id = request.state.user_id
        
        # Process request
        response = None
        error_message = None
        
        try:
            response = await call_next(request)
            status_code = response.status_code
        
        except Exception as e:
            logger.error(f"Request failed: {e}")
            status_code = 500
            error_message = str(e)
            raise
        
        finally:
            # Calculate latency
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Record metric (async, don't block response)
            try:
                await self.collector.record_request(
                    endpoint=request.url.path,
                    method=request.method,
                    status_code=status_code,
                    latency_ms=latency_ms,
                    user_id=user_id,
                    error_message=error_message
                )
            except Exception as e:
                # Don't fail request if metrics fail
                logger.warning(f"Failed to record metrics: {e}")
        
        return response
