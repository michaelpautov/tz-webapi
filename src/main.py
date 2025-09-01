import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from src.config import get_settings
from src.database.connection import init_database, close_database
from src.api.middleware.rate_limiting import RateLimitMiddleware, GeminiRateLimitMiddleware
from src.api.middleware.security import SecurityHeadersMiddleware, PublusCompatibilityMiddleware, ErrorHandlingMiddleware
from src.api.middleware.monitoring import MonitoringMiddleware, HealthCheckMiddleware
from src.api.endpoints import content, bookmarks, markers, cfi, search, social, ai_features, monitoring

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting PUBLUS AI Reader API")
    try:
        await init_database()
        logger.info("Application startup completed")
        yield
    except Exception as e:
        logger.error("Failed to start application", error=str(e))
        raise
    finally:
        # Shutdown
        logger.info("Shutting down PUBLUS AI Reader API")
        await close_database()
        logger.info("Application shutdown completed")

def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    settings = get_settings()
    
    # Create FastAPI app
    app = FastAPI(
        title="PUBLUS AI Reader WebAPI",
        description="AI-Enhanced EPUB Reader WebAPI with Gemini Integration",
        version="1.0.0",
        docs_url=settings.docs_url if settings.enable_docs else None,
        redoc_url=settings.redoc_url if settings.enable_docs else None,
        lifespan=lifespan,
        debug=settings.debug
    )
    
    # Add security and error handling middleware (first)
    app.add_middleware(ErrorHandlingMiddleware)
    app.add_middleware(HealthCheckMiddleware)
    app.add_middleware(MonitoringMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(PublusCompatibilityMiddleware)
    
    # Add rate limiting middleware
    app.add_middleware(RateLimitMiddleware, calls_per_minute=settings.rate_limit_per_minute)
    app.add_middleware(GeminiRateLimitMiddleware, gemini_calls_per_minute=settings.gemini_rate_limit_per_minute)
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add trusted host middleware for production
    if settings.is_production:
        app.add_middleware(
            TrustedHostMiddleware, 
            allowed_hosts=["*"]  # Configure with actual allowed hosts in production
        )
    
    # Health check endpoint
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint"""
        return {
            "status": "healthy",
            "service": "PUBLUS AI Reader API",
            "version": "1.0.0",
            "environment": settings.environment
        }
    
    # Include API routers
    app.include_router(content.router)
    app.include_router(bookmarks.router)
    app.include_router(markers.router)
    app.include_router(cfi.router)
    app.include_router(search.router)
    app.include_router(social.router)
    app.include_router(ai_features.router)
    app.include_router(monitoring.router)
    
    # Mount static files for demo interface
    app.mount("/static", StaticFiles(directory="static"), name="static")
    
    # Root endpoint
    @app.get("/", tags=["Root"])
    async def root():
        """Root endpoint with API information"""
        return {
            "message": "PUBLUS AI Reader WebAPI",
            "version": "1.0.0",
            "docs_url": settings.docs_url if settings.enable_docs else None,
            "health_url": "/health",
            "endpoints": {
                "content_auth": "/c",
                "trial_page_auth": "/lc",
                "get_bookmarks": "/gb",
                "save_bookmarks": "/pb",
                "get_markers": "/gm",
                "save_markers": "/pm",
                "analyze_markers": "/markers/analyze",
                "page_from_cfi": "/pfc",
                "region_from_cfi": "/ric",
                "cfi_from_region": "/cri",
                "search_content": "/s",
                "ai_search": "/search/ai",
                "twitter_message": "/tm",
                "facebook_message": "/fm",
                "end_page_info": "/lpi",
                "ai_recommendations": "/ai/recommendations",
                "ai_reading_analysis": "/ai/analyze/reading-patterns",
                "ai_marker_enhancement": "/ai/enhance/markers",
                "system_metrics": "/monitoring/metrics",
                "detailed_health": "/monitoring/health/detailed",
                "demo_interface": "/static/index.html"
            }
        }
    
    logger.info("FastAPI application created", 
                environment=settings.environment,
                debug=settings.debug,
                cors_origins=settings.cors_origins_list)
    
    return app

# Create the app instance
app = create_app()

if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.reload_on_change and settings.is_development,
        log_level=settings.log_level.lower(),
        workers=settings.api_workers if not settings.is_development else 1
    )
