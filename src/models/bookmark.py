from typing import Optional
from datetime import datetime
from sqlalchemy import String, Integer, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin

class Bookmark(Base, TimestampMixin):
    """Bookmark model for storing reading positions and bookmarks"""
    __tablename__ = "bookmarks"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Foreign keys
    cid: Mapped[str] = mapped_column(String(255), ForeignKey("contents.cid"), nullable=False)
    u1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    u2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Reading position data
    position: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Page number or percentage
    date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Bookmark name like "しおり1"
    
    # Reading progress
    progress_percentage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 0-100
    content_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    finished: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Bookmark management
    bookmark_suffix_max: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Timestamp for conflict resolution
    sync_timestamp: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Relationship
    content = relationship("Content", back_populates="bookmarks")
    
    def __repr__(self):
        return f"<Bookmark(id={self.id}, cid='{self.cid}', name='{self.name}')>"
