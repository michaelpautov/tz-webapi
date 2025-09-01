import time
from typing import Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from src.services.monitoring import metrics_collector, performance_monitor
import structlog

logger = structlog.get_logger(__name__)

class MonitoringMiddleware(BaseHTTPMiddleware):
    """Middleware for collecting performance and usage metrics"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        # Record request start time
        start_time = time.time()
        
        # Extract user info for metrics
        user_id = request.cookies.get("u1") or request.cookies.get("u2")
        content_id = request.query_params.get("cid")
        
        # Process request
        response = await call_next(request)
        
        # Calculate response time
        end_time = time.time()
        response_time_ms = (end_time - start_time) * 1000
        
        # Record metrics
        metrics_collector.record_api_call(
            endpoint=request.url.path,
            method=request.method,
            status_code=response.status_code,
            response_time_ms=response_time_ms,
            user_id=user_id,
            content_id=content_id
        )
        
        # Track performance
        await performance_monitor.track_request(
            endpoint=request.url.path,
            method=request.method,
            start_time=start_time,
            end_time=end_time,
            status_code=response.status_code
        )
        
        # Add performance headers
        if hasattr(response, 'headers'):
            response.headers["X-Response-Time"] = f"{response_time_ms:.2f}ms"
            response.headers["X-Request-ID"] = f"{int(start_time * 1000)}"
        
        return response

class HealthCheckMiddleware(BaseHTTPMiddleware):
    """Middleware for health monitoring and circuit breaker pattern"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.error_count = 0
        self.error_threshold = 10  # Circuit breaker threshold
        self.last_error_reset = time.time()
        self.circuit_open = False
    
    async def dispatch(self, request: Request, call_next):
        # Check circuit breaker
        current_time = time.time()
        
        # Reset error count every 5 minutes
        if current_time - self.last_error_reset > 300:
            self.error_count = 0
            self.circuit_open = False
            self.last_error_reset = current_time
        
        # If circuit is open, return service unavailable for non-health endpoints
        if self.circuit_open and request.url.path not in ["/health", "/metrics"]:
            logger.warning("Circuit breaker open, rejecting request", 
                          endpoint=request.url.path)
            return Response(
                content='{"status": "503", "message": "Service temporarily unavailable"}',
                status_code=503,
                media_type="application/json"
            )
        
        try:
            response = await call_next(request)
            
            # Reset error count on successful requests
            if response.status_code < 500:
                self.error_count = max(0, self.error_count - 1)
            else:
                self.error_count += 1
                
                # Open circuit breaker if too many errors
                if self.error_count >= self.error_threshold:
                    self.circuit_open = True
                    logger.error("Circuit breaker opened due to high error rate",
                               error_count=self.error_count,
                               threshold=self.error_threshold)
            
            return response
            
        except Exception as e:
            self.error_count += 1
            logger.error("Request processing failed", 
                        endpoint=request.url.path,
                        error=str(e),
                        error_count=self.error_count)
            
            if self.error_count >= self.error_threshold:
                self.circuit_open = True
            
            raise
