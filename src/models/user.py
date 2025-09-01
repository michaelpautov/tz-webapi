from typing import Optional
from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base, TimestampMixin

class User(Base, TimestampMixin):
    """User model for authentication and preferences"""
    __tablename__ = "users"
    
    # Primary key
    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    
    # User identifiers (from cookies)
    u1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, unique=True)
    u2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, unique=True)
    
    # User preferences
    preferred_language: Mapped[str] = mapped_column(String(10), default="ja")
    enable_ai_features: Mapped[bool] = mapped_column(Boolean, default=True)
    enable_recommendations: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Session management
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    def __repr__(self):
        return f"<User(id='{self.id}', u1='{self.u1}')>"
