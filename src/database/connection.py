import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from src.config import get_settings
from src.models.base import Base
import structlog

logger = structlog.get_logger(__name__)

class DatabaseManager:
    """Database connection manager"""
    
    def __init__(self):
        self.settings = get_settings()
        self._engine = None
        self._session_maker = None
        
    def get_engine(self):
        """Get or create database engine"""
        if self._engine is None:
            # Convert postgresql:// to postgresql+asyncpg://
            database_url = self.settings.database_url
            if database_url.startswith("postgresql://"):
                database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
            
            engine_kwargs = {
                "echo": self.settings.debug,
                "pool_pre_ping": True,
            }
            
            # Use NullPool for Cloud SQL connections
            if self.settings.cloud_sql_connection_name:
                engine_kwargs["poolclass"] = NullPool
            
            self._engine = create_async_engine(database_url, **engine_kwargs)
            logger.info("Database engine created", url=database_url.split("@")[-1])  # Hide credentials
            
        return self._engine
    
    def get_session_maker(self):
        """Get or create session maker"""
        if self._session_maker is None:
            engine = self.get_engine()
            self._session_maker = async_sessionmaker(
                engine, 
                class_=AsyncSession,
                expire_on_commit=False
            )
            logger.info("Database session maker created")
            
        return self._session_maker
    
    async def create_tables(self):
        """Create all database tables"""
        engine = self.get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created")
    
    async def drop_tables(self):
        """Drop all database tables (use with caution!)"""
        engine = self.get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        logger.warning("Database tables dropped")
    
    async def close(self):
        """Close database connections"""
        if self._engine:
            await self._engine.dispose()
            logger.info("Database connections closed")

# Global database manager instance
db_manager = DatabaseManager()

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session for dependency injection"""
    session_maker = db_manager.get_session_maker()
    async with session_maker() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error("Database session error", error=str(e))
            raise
        finally:
            try:
                await session.close()
            except Exception as e:
                logger.warning("Error closing session", error=str(e))

async def init_database():
    """Initialize database on startup"""
    try:
        await db_manager.create_tables()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e))
        raise

async def close_database():
    """Close database connections on shutdown"""
    try:
        await db_manager.close()
        logger.info("Database connections closed successfully")
    except Exception as e:
        logger.error("Error closing database connections", error=str(e))
