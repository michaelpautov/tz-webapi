from typing import Optional, Dict, Any, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Query, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from src.database.connection import get_db_session
from src.models.bookmark import Bookmark
from src.models.content import Content
from src.models.user import User
from src.services.auth import get_current_user
import json
import urllib.parse
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="", tags=["Bookmark Synchronization"])

@router.get("/gb")
async def get_bookmarks(
    request: Request,
    cid: str = Query(..., description="Content identifier"),
    u1: Optional[str] = Query(None, description="User identifier 1"),
    u2: Optional[str] = Query(None, description="User identifier 2"),
    timestamp: str = Query("", description="Last sync timestamp for conflict detection"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Get Bookmarks API - Retrieve bookmark and resume information
    
    Returns bookmarks and reading position data for synchronization.
    Supports timestamp-based conflict detection.
    """
    logger.info("Get bookmarks request", 
                cid=cid, u1=u1, u2=u2, timestamp=timestamp,
                user_id=current_user.id if current_user else None)
    
    try:
        # Build query for user's bookmarks
        query = select(Bookmark).where(Bookmark.cid == cid)
        
        # Filter by user identifiers
        if u1 or u2:
            user_conditions = []
            if u1:
                user_conditions.append(Bookmark.u1 == u1)
            if u2:
                user_conditions.append(Bookmark.u2 == u2)
            query = query.where(and_(*user_conditions))
        
        # Order by creation date
        query = query.order_by(desc(Bookmark.created_at))
        
        result = await db.execute(query)
        bookmarks = result.scalars().all()
        
        if not bookmarks:
            # No bookmarks found, return empty structure
            response_data = {
                "status": "200",
                "timestamp": datetime.utcnow().isoformat(),
                "date": "",
                "position": "",
                "type": "",
                "finished": 0,
                "bookmark_suffix_max": 1,
                "bookmarks": []
            }
            logger.info("No bookmarks found", cid=cid)
            return response_data
        
        # Get the latest reading position (most recent bookmark)
        latest_bookmark = bookmarks[0]
        
        # Check if timestamp matches (no changes since last sync)
        if timestamp and latest_bookmark.sync_timestamp == timestamp:
            logger.debug("No bookmark changes since last sync", cid=cid, timestamp=timestamp)
            return {"status": "304"}  # Not modified
        
        # Find bookmark suffix max
        bookmark_suffix_max = 1
        for bookmark in bookmarks:
            if bookmark.name and bookmark.name.startswith("しおり"):
                try:
                    suffix = int(bookmark.name.replace("しおり", ""))
                    bookmark_suffix_max = max(bookmark_suffix_max, suffix + 1)
                except ValueError:
                    pass
        
        # Build response
        current_timestamp = datetime.utcnow().isoformat()
        
        response_data = {
            "status": "200",
            "timestamp": current_timestamp,
            "date": latest_bookmark.date.isoformat() if latest_bookmark.date else "",
            "position": latest_bookmark.position or "",
            "type": latest_bookmark.content_type or "",
            "finished": 1 if latest_bookmark.finished else 0,
            "bookmark_suffix_max": bookmark_suffix_max,
            "bookmarks": []
        }
        
        # Add bookmarks to response
        for bookmark in bookmarks:
            if bookmark.name:  # Only include named bookmarks
                bookmark_data = {
                    "position": bookmark.position or "",
                    "label": bookmark.label or "",
                    "date": bookmark.date.isoformat() if bookmark.date else "",
                    "name": bookmark.name or ""
                }
                response_data["bookmarks"].append(bookmark_data)
        
        logger.info("Bookmarks retrieved successfully", 
                   cid=cid, count=len(response_data["bookmarks"]))
        
        return response_data
    
    except Exception as e:
        logger.error("Failed to get bookmarks", cid=cid, error=str(e), exc_info=True)
        return {"status": "503"}

@router.post("/pb")
async def save_bookmarks(
    request: Request,
    cid: str = Form(..., description="Content identifier"),
    u1: Optional[str] = Form(None, description="User identifier 1"),
    u2: Optional[str] = Form(None, description="User identifier 2"),
    bookmark: str = Form(..., description="Bookmark data as percent-encoded JSON"),
    timestamp: str = Form("", description="Last sync timestamp for conflict detection"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Save Bookmarks API - Store bookmark and resume information
    
    Receives bookmark data and stores it with conflict detection.
    Uses timestamp-based synchronization to prevent data loss.
    """
    logger.info("Save bookmarks request", 
                cid=cid, u1=u1, u2=u2, timestamp=timestamp,
                user_id=current_user.id if current_user else None)
    
    try:
        # Decode bookmark data
        bookmark_data = json.loads(urllib.parse.unquote(bookmark))
        
        logger.debug("Bookmark data received", data=bookmark_data)
        
        # Check for conflicts by comparing timestamps
        if timestamp:
            # Get latest bookmark for conflict detection
            query = select(Bookmark).where(Bookmark.cid == cid)
            if u1:
                query = query.where(Bookmark.u1 == u1)
            elif u2:
                query = query.where(Bookmark.u2 == u2)
            
            result = await db.execute(query.order_by(desc(Bookmark.created_at)).limit(1))
            latest_bookmark = result.scalar_one_or_none()
            
            if (latest_bookmark and 
                latest_bookmark.sync_timestamp and 
                latest_bookmark.sync_timestamp != timestamp):
                logger.warning("Bookmark conflict detected", 
                              cid=cid, 
                              client_timestamp=timestamp,
                              server_timestamp=latest_bookmark.sync_timestamp)
                # In production, implement conflict resolution strategy
                # For now, server wins (return 200 to trigger client refresh)
        
        # Ensure content exists before creating bookmarks
        from src.models.content import Content
        content_result = await db.execute(select(Content).where(Content.cid == cid))
        content = content_result.scalar_one_or_none()
        
        if not content:
            # Create content record if it doesn't exist
            content = Content(
                cid=cid,
                title=f"Content {cid}",
                content_type=0,
                url=f"https://storage.googleapis.com/publus-content/{cid}/content.epub"
            )
            db.add(content)
            await db.flush()  # Ensure content is created before bookmarks
        
        # Create new bookmark entry for reading position
        current_timestamp = datetime.utcnow().isoformat()
        
        reading_position = Bookmark(
            cid=cid,
            u1=u1,
            u2=u2,
            position=bookmark_data.get("position", ""),
            label=str(bookmark_data.get("pr", 0)) + "%",  # Progress percentage
            date=datetime.fromisoformat(bookmark_data["date"]) if bookmark_data.get("date") else datetime.utcnow(),
            name=None,  # Reading position, not a named bookmark
            progress_percentage=bookmark_data.get("pr", 0),
            content_type=bookmark_data.get("type", ""),
            finished=bool(bookmark_data.get("finished", 0)),
            bookmark_suffix_max=bookmark_data.get("bookmark_suffix_max", 1),
            sync_timestamp=current_timestamp
        )
        
        db.add(reading_position)
        
        # Add named bookmarks
        bookmarks_list = bookmark_data.get("bookmarks", [])
        for bm_data in bookmarks_list:
            named_bookmark = Bookmark(
                cid=cid,
                u1=u1,
                u2=u2,
                position=bm_data.get("position", ""),
                label=bm_data.get("label", ""),
                date=datetime.fromisoformat(bm_data["date"]) if bm_data.get("date") else datetime.utcnow(),
                name=bm_data.get("name", ""),
                sync_timestamp=current_timestamp
            )
            db.add(named_bookmark)
        
        await db.commit()
        
        logger.info("Bookmarks saved successfully", 
                   cid=cid, 
                   reading_position=bool(bookmark_data.get("position")),
                   named_bookmarks=len(bookmarks_list))
        
        return {"status": "200"}
    
    except json.JSONDecodeError as e:
        logger.error("Invalid bookmark JSON data", cid=cid, error=str(e))
        return {"status": "400"}
    
    except Exception as e:
        logger.error("Failed to save bookmarks", cid=cid, error=str(e), exc_info=True)
        return {"status": "503"}

async def _cleanup_old_bookmarks(db: AsyncSession, cid: str, user_id: str, keep_count: int = 50):
    """
    Clean up old bookmark entries to prevent database bloat
    Keeps the most recent entries per user/content combination
    """
    try:
        # Get bookmarks ordered by creation date
        query = (select(Bookmark)
                .where(and_(Bookmark.cid == cid, Bookmark.u1 == user_id))
                .order_by(desc(Bookmark.created_at))
                .offset(keep_count))
        
        result = await db.execute(query)
        old_bookmarks = result.scalars().all()
        
        if old_bookmarks:
            for bookmark in old_bookmarks:
                await db.delete(bookmark)
            
            logger.info("Cleaned up old bookmarks", 
                       cid=cid, user_id=user_id, removed=len(old_bookmarks))
    
    except Exception as e:
        logger.warning("Bookmark cleanup failed", error=str(e))
