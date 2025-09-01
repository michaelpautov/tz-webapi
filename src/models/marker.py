from typing import Optional
from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin

class Marker(Base, TimestampMixin):
    """Marker model for storing highlights and annotations"""
    __tablename__ = "markers"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Foreign keys
    cid: Mapped[str] = mapped_column(String(255), ForeignKey("contents.cid"), nullable=False)
    u1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    u2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Marker position and content
    epubcfi: Mapped[str] = mapped_column(Text, nullable=False)  # EPUB CFI position
    text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Highlighted text
    memo: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # User annotation
    
    # Visual properties
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#ffffff")  # Hex color
    shape: Mapped[str] = mapped_column(String(50), nullable=False, default="rect")  # Marker shape
    
    # Metadata
    date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Browser-specific data (stored as JSON)
    appendix: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Timestamp for conflict resolution
    sync_timestamp: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Relationship
    content = relationship("Content", back_populates="markers")
    
    def __repr__(self):
        return f"<Marker(id={self.id}, cid='{self.cid}', text='{self.text[:50]}...')>"
