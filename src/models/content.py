from typing import Optional
from sqlalchemy import String, Integer, Text, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin

class Content(Base, TimestampMixin):
    """Content model for EPUB books"""
    __tablename__ = "contents"
    
    # Primary key
    cid: Mapped[str] = mapped_column(String(255), primary_key=True)
    
    # Basic content info
    title: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    content_type: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 0=EPUB, 1=Fixed, 2=OMF
    url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Trial reading settings
    is_trial: Mapped[bool] = mapped_column(Boolean, default=False)
    last_page: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Scroll settings
    forced_vertical_scroll: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Authentication info
    auth_info: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Tracking barcode
    tracking_barcode: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relationships
    bookmarks = relationship("Bookmark", back_populates="content", cascade="all, delete-orphan")
    markers = relationship("Marker", back_populates="content", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Content(cid='{self.cid}', title='{self.title}')>"
