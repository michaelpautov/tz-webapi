from functools import lru_cache
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # GCP Configuration
    google_cloud_project: str = Field(alias="GOOGLE_CLOUD_PROJECT")
    google_application_credentials: str = Field(alias="GOOGLE_APPLICATION_CREDENTIALS")
    gcp_region: str = Field(default="us-central1", alias="GCP_REGION")
    project_number: str = Field(alias="PROJECT_NUMBER")
    
    # Vertex AI / Gemini
    vertex_ai_location: str = Field(default="us-central1", alias="VERTEX_AI_LOCATION")
    gemini_model_name: str = Field(default="gemini-pro", alias="GEMINI_MODEL_NAME")
    gemini_project_id: str = Field(alias="GEMINI_PROJECT_ID")
    
    # Database
    database_url: str = Field(alias="DATABASE_URL")
    cloud_sql_connection_name: Optional[str] = Field(default=None, alias="CLOUD_SQL_CONNECTION_NAME")
    cloud_sql_database_url: Optional[str] = Field(default=None, alias="CLOUD_SQL_DATABASE_URL")
    
    # Redis Cache
    redis_url: str = Field(default="redis://localhost:6379", alias="REDIS_URL")
    redis_password: Optional[str] = Field(default=None, alias="REDIS_PASSWORD")
    redis_db: int = Field(default=0, alias="REDIS_DB")
    
    # Application Settings
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=False, alias="DEBUG")
    secret_key: str = Field(alias="SECRET_KEY")
    cors_origins: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")
    
    # File Storage
    gcs_bucket_name: str = Field(alias="GCS_BUCKET_NAME")
    epub_storage_path: str = Field(default="epub-files/", alias="EPUB_STORAGE_PATH")
    static_files_bucket: str = Field(alias="STATIC_FILES_BUCKET")
    upload_max_size: int = Field(default=52428800, alias="UPLOAD_MAX_SIZE")  # 50MB
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_workers: int = Field(default=1, alias="API_WORKERS")
    max_request_size: str = Field(default="50MB", alias="MAX_REQUEST_SIZE")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")
    
    # Security & Authentication
    jwt_secret_key: str = Field(alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=60, alias="JWT_EXPIRE_MINUTES")
    bcrypt_rounds: int = Field(default=12, alias="BCRYPT_ROUNDS")
    
    # Monitoring & Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    enable_metrics: bool = Field(default=True, alias="ENABLE_METRICS")
    enable_tracing: bool = Field(default=False, alias="ENABLE_TRACING")
    sentry_dsn: Optional[str] = Field(default=None, alias="SENTRY_DSN")
    
    # Feature Flags
    enable_ai_search: bool = Field(default=True, alias="ENABLE_AI_SEARCH")
    enable_recommendations: bool = Field(default=True, alias="ENABLE_RECOMMENDATIONS")
    enable_auto_bookmarks: bool = Field(default=True, alias="ENABLE_AUTO_BOOKMARKS")
    enable_social_features: bool = Field(default=True, alias="ENABLE_SOCIAL_FEATURES")
    enable_cfi_functions: bool = Field(default=True, alias="ENABLE_CFI_FUNCTIONS")
    enable_marker_sync: bool = Field(default=True, alias="ENABLE_MARKER_SYNC")
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=60, alias="RATE_LIMIT_PER_MINUTE")
    gemini_rate_limit_per_minute: int = Field(default=50, alias="GEMINI_RATE_LIMIT_PER_MINUTE")
    
    # Cache Settings
    cache_ttl_seconds: int = Field(default=3600, alias="CACHE_TTL_SECONDS")
    bookmark_cache_ttl: int = Field(default=1800, alias="BOOKMARK_CACHE_TTL")
    content_cache_ttl: int = Field(default=7200, alias="CONTENT_CACHE_TTL")
    
    # Development Tools
    reload_on_change: bool = Field(default=True, alias="RELOAD_ON_CHANGE")
    enable_docs: bool = Field(default=True, alias="ENABLE_DOCS")
    docs_url: str = Field(default="/docs", alias="DOCS_URL")
    redoc_url: str = Field(default="/redoc", alias="REDOC_URL")
    
    @property
    def cors_origins_list(self) -> list[str]:
        """Convert CORS origins string to list"""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.environment.lower() == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return self.environment.lower() == "production"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
