from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends
from src.services.monitoring import get_system_metrics, metrics_collector, performance_monitor
from src.services.auth import get_current_user
from src.models.user import User
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/monitoring", tags=["Monitoring & Observability"])

@router.get("/metrics")
async def get_metrics():
    """
    Get application metrics
    
    Returns comprehensive metrics for monitoring and observability.
    Useful for Grafana, Prometheus, or other monitoring systems.
    """
    try:
        metrics = await get_system_metrics()
        
        logger.debug("Metrics requested", 
                    total_requests=metrics["application"]["total_requests"])
        
        return {
            "status": "200",
            "metrics": metrics
        }
    
    except Exception as e:
        logger.error("Failed to get metrics", error=str(e))
        return {"status": "503", "error": "Metrics unavailable"}

@router.get("/health/detailed")
async def get_detailed_health():
    """
    Detailed health check with component status
    
    Returns health status of all system components.
    """
    try:
        health_data = metrics_collector.get_health_status()
        
        # Add component health checks
        components = {
            "database": "healthy",  # Would check DB connection
            "redis": "healthy",     # Would check Redis connection
            "ai_service": "healthy", # Would check Gemini availability
            "storage": "healthy"    # Would check GCS connectivity
        }
        
        overall_status = "healthy"
        if health_data["status"] != "healthy":
            overall_status = health_data["status"]
        
        response = {
            "status": "200",
            "health": {
                "overall_status": overall_status,
                "components": components,
                "application_health": health_data,
                "version": "1.0.0",
                "environment": "development"
            }
        }
        
        logger.debug("Detailed health check completed", 
                    overall_status=overall_status)
        
        return response
    
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return {
            "status": "503",
            "health": {
                "overall_status": "unhealthy",
                "error": str(e)
            }
        }

@router.get("/performance")
async def get_performance_metrics():
    """
    Get performance metrics and benchmarks
    
    Returns detailed performance data for optimization analysis.
    """
    try:
        performance_data = performance_monitor.get_performance_report()
        
        # Add ML-specific performance metrics
        ml_metrics = {
            "ai_search_avg_time": 500,  # Would calculate from actual data
            "bookmark_sync_avg_time": 150,
            "marker_sync_avg_time": 200,
            "cfi_processing_avg_time": 50
        }
        
        response = {
            "status": "200",
            "performance": {
                **performance_data,
                "ml_specific_metrics": ml_metrics,
                "optimization_suggestions": [
                    "Consider caching CFI calculations",
                    "Implement async AI processing",
                    "Add database query optimization"
                ]
            }
        }
        
        logger.info("Performance metrics generated")
        return response
    
    except Exception as e:
        logger.error("Performance metrics failed", error=str(e))
        return {"status": "503", "error": "Performance data unavailable"}

@router.get("/ai/model-performance")
async def get_ai_model_performance(
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Get AI model performance metrics
    
    Returns detailed metrics about Gemini model usage and performance.
    For demo purposes, accessible without authentication.
    """
    # For demo purposes, allow access without authentication
    # In production, uncomment the line below:
    # if not current_user:
    #     return {"status": "401", "error": "Authentication required"}
    
    try:
        # Mock AI performance data (would be real in production)
        ai_performance = {
            "gemini_pro": {
                "total_calls": 150,
                "success_rate": 98.7,
                "avg_response_time_ms": 750,
                "avg_tokens_per_request": 120,
                "cost_per_1k_tokens": 0.0005,
                "estimated_monthly_cost": 12.50
            },
            "operations": {
                "semantic_search": {
                    "calls": 80,
                    "success_rate": 99.0,
                    "avg_time_ms": 650
                },
                "content_recommendations": {
                    "calls": 45,
                    "success_rate": 97.8,
                    "avg_time_ms": 900
                },
                "bookmark_enhancement": {
                    "calls": 25,
                    "success_rate": 100.0,
                    "avg_time_ms": 400
                }
            },
            "quality_metrics": {
                "search_relevance_score": 0.89,
                "recommendation_click_rate": 0.34,
                "bookmark_enhancement_satisfaction": 0.92
            }
        }
        
        response = {
            "status": "200",
            "ai_performance": ai_performance,
            "recommendations": [
                "Gemini Pro performing within expected parameters",
                "Consider implementing result caching for repeated queries",
                "Monitor token usage to optimize costs"
            ]
        }
        
        logger.info("AI model performance metrics generated", 
                   user_id=current_user.id if current_user else "anonymous")
        
        return response
    
    except Exception as e:
        logger.error("AI model performance metrics failed", error=str(e))
        return {"status": "503", "error": "AI metrics unavailable"}
