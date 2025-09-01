import time
import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict, deque
from src.config import get_settings
import structlog

logger = structlog.get_logger(__name__)

@dataclass
class MetricPoint:
    """Single metric measurement"""
    name: str
    value: float
    timestamp: float
    labels: Dict[str, str]

@dataclass
class PerformanceMetrics:
    """Performance metrics for API endpoints"""
    endpoint: str
    method: str
    status_code: int
    response_time_ms: float
    timestamp: float
    user_id: Optional[str] = None
    content_id: Optional[str] = None

class MetricsCollector:
    """Collect and store application metrics"""
    
    def __init__(self):
        self.settings = get_settings()
        self.metrics: deque = deque(maxlen=10000)  # Keep last 10k metrics
        self.counters: Dict[str, int] = defaultdict(int)
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        
    def record_api_call(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        response_time_ms: float,
        user_id: Optional[str] = None,
        content_id: Optional[str] = None
    ):
        """Record API call metrics"""
        metric = PerformanceMetrics(
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            response_time_ms=response_time_ms,
            timestamp=time.time(),
            user_id=user_id,
            content_id=content_id
        )
        
        self.metrics.append(metric)
        
        # Update counters
        self.counters[f"api_calls_total_{endpoint}_{method}"] += 1
        self.counters[f"api_calls_status_{status_code}"] += 1
        
        # Update histograms
        self.histograms[f"response_time_{endpoint}"].append(response_time_ms)
        
        # Update gauges
        self.gauges["last_response_time"] = response_time_ms
        
        logger.debug("API call recorded", 
                    endpoint=endpoint, 
                    method=method,
                    status_code=status_code,
                    response_time_ms=response_time_ms)
    
    def record_ai_usage(
        self,
        model_name: str,
        operation: str,
        tokens_used: int,
        response_time_ms: float,
        success: bool
    ):
        """Record AI/ML model usage metrics"""
        self.counters[f"ai_calls_total_{model_name}_{operation}"] += 1
        self.counters[f"ai_tokens_used_{model_name}"] += tokens_used
        
        if success:
            self.counters[f"ai_calls_success_{model_name}"] += 1
        else:
            self.counters[f"ai_calls_error_{model_name}"] += 1
        
        self.histograms[f"ai_response_time_{model_name}"].append(response_time_ms)
        
        logger.info("AI usage recorded",
                   model=model_name,
                   operation=operation,
                   tokens=tokens_used,
                   success=success,
                   response_time_ms=response_time_ms)
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get comprehensive metrics summary"""
        now = time.time()
        last_hour = now - 3600
        
        # Filter recent metrics
        recent_metrics = [m for m in self.metrics if m.timestamp > last_hour]
        
        # Calculate statistics
        total_requests = len(recent_metrics)
        avg_response_time = sum(m.response_time_ms for m in recent_metrics) / total_requests if total_requests > 0 else 0
        
        # Status code distribution
        status_codes = defaultdict(int)
        for metric in recent_metrics:
            status_codes[metric.status_code] += 1
        
        # Endpoint popularity
        endpoint_counts = defaultdict(int)
        for metric in recent_metrics:
            endpoint_counts[metric.endpoint] += 1
        
        # Error rate
        error_count = sum(1 for m in recent_metrics if m.status_code >= 400)
        error_rate = error_count / total_requests if total_requests > 0 else 0
        
        return {
            "period": "last_hour",
            "total_requests": total_requests,
            "average_response_time_ms": round(avg_response_time, 2),
            "error_rate": round(error_rate * 100, 2),
            "status_codes": dict(status_codes),
            "popular_endpoints": dict(sorted(endpoint_counts.items(), key=lambda x: x[1], reverse=True)[:5]),
            "counters": dict(self.counters),
            "current_gauges": dict(self.gauges),
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get system health status"""
        now = time.time()
        last_5_minutes = now - 300
        
        recent_metrics = [m for m in self.metrics if m.timestamp > last_5_minutes]
        
        # Check for issues
        issues = []
        
        # High error rate
        if recent_metrics:
            error_count = sum(1 for m in recent_metrics if m.status_code >= 500)
            error_rate = error_count / len(recent_metrics)
            if error_rate > 0.05:  # 5% error rate threshold
                issues.append(f"High error rate: {error_rate*100:.1f}%")
        
        # Slow response times
        if recent_metrics:
            avg_response_time = sum(m.response_time_ms for m in recent_metrics) / len(recent_metrics)
            if avg_response_time > 2000:  # 2 second threshold
                issues.append(f"Slow responses: {avg_response_time:.0f}ms avg")
        
        # Determine overall health
        if not issues:
            health_status = "healthy"
        elif len(issues) == 1:
            health_status = "degraded"
        else:
            health_status = "unhealthy"
        
        return {
            "status": health_status,
            "issues": issues,
            "uptime_minutes": int((now - (min(m.timestamp for m in self.metrics) if self.metrics else now)) / 60),
            "total_requests": len(self.metrics),
            "last_check": datetime.utcnow().isoformat()
        }

class PerformanceMonitor:
    """Monitor application performance and resource usage"""
    
    def __init__(self):
        self.start_time = time.time()
        self.request_counts = defaultdict(int)
        self.response_times = defaultdict(list)
        
    async def track_request(
        self,
        endpoint: str,
        method: str,
        start_time: float,
        end_time: float,
        status_code: int
    ):
        """Track individual request performance"""
        response_time = (end_time - start_time) * 1000  # Convert to milliseconds
        
        self.request_counts[f"{method} {endpoint}"] += 1
        self.response_times[endpoint].append(response_time)
        
        # Keep only recent response times
        if len(self.response_times[endpoint]) > 100:
            self.response_times[endpoint] = self.response_times[endpoint][-100:]
        
        # Log slow requests
        if response_time > 1000:  # 1 second threshold
            logger.warning("Slow request detected",
                          endpoint=endpoint,
                          method=method,
                          response_time_ms=response_time,
                          status_code=status_code)
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Generate performance report"""
        uptime = time.time() - self.start_time
        
        # Calculate average response times per endpoint
        avg_response_times = {}
        for endpoint, times in self.response_times.items():
            if times:
                avg_response_times[endpoint] = sum(times) / len(times)
        
        # Find slowest endpoints
        slowest_endpoints = sorted(
            avg_response_times.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        return {
            "uptime_seconds": round(uptime, 2),
            "total_requests": sum(self.request_counts.values()),
            "requests_per_second": sum(self.request_counts.values()) / uptime if uptime > 0 else 0,
            "average_response_times": {k: round(v, 2) for k, v in avg_response_times.items()},
            "slowest_endpoints": [(endpoint, round(time, 2)) for endpoint, time in slowest_endpoints],
            "request_distribution": dict(self.request_counts),
            "generated_at": datetime.utcnow().isoformat()
        }

class AIModelMonitor:
    """Monitor AI model performance and usage"""
    
    def __init__(self):
        self.model_calls = defaultdict(int)
        self.model_errors = defaultdict(int)
        self.model_response_times = defaultdict(list)
        self.token_usage = defaultdict(int)
        
    def record_model_call(
        self,
        model_name: str,
        operation: str,
        success: bool,
        response_time_ms: float,
        tokens_used: int = 0
    ):
        """Record AI model usage"""
        key = f"{model_name}_{operation}"
        
        self.model_calls[key] += 1
        self.token_usage[model_name] += tokens_used
        self.model_response_times[key].append(response_time_ms)
        
        if not success:
            self.model_errors[key] += 1
        
        # Keep only recent response times
        if len(self.model_response_times[key]) > 100:
            self.model_response_times[key] = self.model_response_times[key][-100:]
        
        logger.info("AI model call recorded",
                   model=model_name,
                   operation=operation,
                   success=success,
                   tokens=tokens_used,
                   response_time_ms=response_time_ms)
    
    def get_model_metrics(self) -> Dict[str, Any]:
        """Get AI model performance metrics"""
        metrics = {}
        
        for model_operation, call_count in self.model_calls.items():
            error_count = self.model_errors.get(model_operation, 0)
            success_rate = (call_count - error_count) / call_count if call_count > 0 else 0
            
            response_times = self.model_response_times.get(model_operation, [])
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            
            metrics[model_operation] = {
                "total_calls": call_count,
                "success_rate": round(success_rate * 100, 2),
                "error_count": error_count,
                "avg_response_time_ms": round(avg_response_time, 2),
                "total_tokens": self.token_usage.get(model_operation.split('_')[0], 0)
            }
        
        return {
            "models": metrics,
            "total_ai_calls": sum(self.model_calls.values()),
            "total_tokens_used": sum(self.token_usage.values()),
            "generated_at": datetime.utcnow().isoformat()
        }

# Global monitoring instances
metrics_collector = MetricsCollector()
performance_monitor = PerformanceMonitor()
ai_model_monitor = AIModelMonitor()

async def get_system_metrics() -> Dict[str, Any]:
    """Get comprehensive system metrics"""
    return {
        "application": metrics_collector.get_metrics_summary(),
        "performance": performance_monitor.get_performance_report(),
        "ai_models": ai_model_monitor.get_model_metrics(),
        "health": metrics_collector.get_health_status(),
        "timestamp": datetime.utcnow().isoformat()
    }
