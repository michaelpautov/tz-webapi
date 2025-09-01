import time
from typing import Dict, Optional
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from src.config import get_settings
import structlog

logger = structlog.get_logger(__name__)

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware to prevent API abuse"""
    
    def __init__(self, app, calls_per_minute: int = 60):
        super().__init__(app)
        self.calls_per_minute = calls_per_minute
        self.clients: Dict[str, Dict[str, any]] = {}
        self.settings = get_settings()
    
    def get_client_id(self, request: Request) -> str:
        """Get client identifier for rate limiting"""
        # Try to get user identifier from cookies first
        u1 = request.cookies.get("u1")
        u2 = request.cookies.get("u2")
        
        if u1:
            return f"user:{u1}"
        elif u2:
            return f"user:{u2}"
        else:
            # Fall back to IP address
            forwarded_for = request.headers.get("X-Forwarded-For")
            if forwarded_for:
                client_ip = forwarded_for.split(",")[0].strip()
            else:
                client_ip = request.client.host if request.client else "unknown"
            return f"ip:{client_ip}"
    
    def is_rate_limited(self, client_id: str) -> tuple[bool, Dict[str, any]]:
        """Check if client is rate limited"""
        current_time = time.time()
        window_start = current_time - 60  # 1 minute window
        
        if client_id not in self.clients:
            self.clients[client_id] = {
                "requests": [],
                "blocked_until": 0
            }
        
        client_data = self.clients[client_id]
        
        # Check if client is temporarily blocked
        if current_time < client_data["blocked_until"]:
            return True, client_data
        
        # Clean old requests outside the window
        client_data["requests"] = [
            req_time for req_time in client_data["requests"] 
            if req_time > window_start
        ]
        
        # Check if limit exceeded
        if len(client_data["requests"]) >= self.calls_per_minute:
            # Block for additional 60 seconds
            client_data["blocked_until"] = current_time + 60
            logger.warning("Rate limit exceeded", 
                         client_id=client_id, 
                         requests_count=len(client_data["requests"]))
            return True, client_data
        
        # Add current request
        client_data["requests"].append(current_time)
        return False, client_data
    
    async def dispatch(self, request: Request, call_next):
        """Process request with rate limiting"""
        # Skip rate limiting for health checks and docs
        if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)
        
        client_id = self.get_client_id(request)
        is_limited, client_data = self.is_rate_limited(client_id)
        
        if is_limited:
            remaining_time = int(client_data["blocked_until"] - time.time())
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "status": "429",
                    "error": "Rate limit exceeded",
                    "message": f"Too many requests. Try again in {remaining_time} seconds.",
                    "retry_after": remaining_time
                },
                headers={
                    "Retry-After": str(remaining_time),
                    "X-RateLimit-Limit": str(self.calls_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(client_data["blocked_until"]))
                }
            )
        
        # Add rate limit headers to successful responses
        response = await call_next(request)
        
        if hasattr(response, 'headers'):
            remaining_requests = max(0, self.calls_per_minute - len(client_data["requests"]))
            response.headers["X-RateLimit-Limit"] = str(self.calls_per_minute)
            response.headers["X-RateLimit-Remaining"] = str(remaining_requests)
            response.headers["X-RateLimit-Reset"] = str(int(time.time() + 60))
        
        return response

class GeminiRateLimitMiddleware(BaseHTTPMiddleware):
    """Special rate limiting for Gemini AI endpoints"""
    
    def __init__(self, app, gemini_calls_per_minute: int = 50):
        super().__init__(app)
        self.gemini_calls_per_minute = gemini_calls_per_minute
        self.gemini_clients: Dict[str, Dict[str, any]] = {}
    
    def is_gemini_endpoint(self, path: str) -> bool:
        """Check if endpoint uses Gemini AI"""
        gemini_endpoints = [
            "/api/v1/search",  # AI-enhanced search
            "/api/v1/recommendations",  # AI recommendations
            "/api/v1/markers/analyze",  # AI marker analysis
        ]
        return any(path.startswith(endpoint) for endpoint in gemini_endpoints)
    
    async def dispatch(self, request: Request, call_next):
        """Process request with Gemini-specific rate limiting"""
        if not self.is_gemini_endpoint(request.url.path):
            return await call_next(request)
        
        # Implement similar rate limiting logic for Gemini endpoints
        # with lower limits to respect Gemini API quotas
        client_id = f"gemini:{request.cookies.get('u1', request.client.host)}"
        current_time = time.time()
        window_start = current_time - 60
        
        if client_id not in self.gemini_clients:
            self.gemini_clients[client_id] = {"requests": []}
        
        client_data = self.gemini_clients[client_id]
        client_data["requests"] = [
            req_time for req_time in client_data["requests"] 
            if req_time > window_start
        ]
        
        if len(client_data["requests"]) >= self.gemini_calls_per_minute:
            logger.warning("Gemini rate limit exceeded", client_id=client_id)
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "status": "429",
                    "error": "AI service rate limit exceeded",
                    "message": "Too many AI requests. Please try again later."
                }
            )
        
        client_data["requests"].append(current_time)
        return await call_next(request)
