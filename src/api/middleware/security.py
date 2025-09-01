from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import structlog

logger = structlog.get_logger(__name__)

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Add security headers
        if hasattr(response, 'headers'):
            # Prevent clickjacking
            response.headers["X-Frame-Options"] = "DENY"
            
            # Prevent MIME type sniffing
            response.headers["X-Content-Type-Options"] = "nosniff"
            
            # Enable XSS protection
            response.headers["X-XSS-Protection"] = "1; mode=block"
            
            # Referrer policy
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            
            # Content Security Policy (allow Swagger UI CDN)
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
                "img-src 'self' data: https:; "
                "font-src 'self' data: https://fonts.gstatic.com; "
                "connect-src 'self' https://api.openai.com https://*.googleapis.com ws://localhost:*"
            )
            
            # Remove server header
            if "server" in response.headers:
                del response.headers["server"]
        
        return response

class PublusCompatibilityMiddleware(BaseHTTPMiddleware):
    """Handle PUBLUS-specific requirements and compatibility"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        # Log PUBLUS-specific request info
        u1 = request.cookies.get("u1")
        u2 = request.cookies.get("u2")
        
        if u1 or u2:
            logger.debug("PUBLUS request", 
                        path=request.url.path, 
                        u1=u1, 
                        u2=u2,
                        method=request.method)
        
        response = await call_next(request)
        
        # Ensure PUBLUS-compatible response format
        if hasattr(response, 'headers'):
            # Add PUBLUS-specific headers if needed
            response.headers["X-PUBLUS-API-Version"] = "1.0.14"
            
            # Ensure proper cache headers for PUBLUS endpoints
            if request.url.path.startswith(("/gb", "/gm", "/lpi")):
                # These endpoints support caching as per PUBLUS spec
                response.headers["Cache-Control"] = "public, max-age=300"
            elif request.url.path.startswith(("/pb", "/pm")):
                # These endpoints should not be cached
                response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        
        return response

class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Global error handling middleware"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as exc:
            logger.error("Unhandled exception", 
                        path=request.url.path,
                        method=request.method,
                        error=str(exc),
                        exc_info=True)
            
            # Return PUBLUS-compatible error response
            return JSONResponse(
                status_code=500,
                content={
                    "status": "503",  # PUBLUS uses "503" for system errors
                    "error": "Internal server error",
                    "message": "System temporarily unavailable"
                }
            )
