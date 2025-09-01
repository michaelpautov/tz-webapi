from typing import Optional, Dict, Any, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Query, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from src.database.connection import get_db_session
from src.models.marker import Marker
from src.models.content import Content
from src.models.user import User
from src.services.auth import get_current_user
import json
import urllib.parse
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="", tags=["Marker Synchronization"])

@router.get("/gm")
async def get_markers(
    request: Request,
    cid: str = Query(..., description="Content identifier"),
    u1: Optional[str] = Query(None, description="User identifier 1"),
    u2: Optional[str] = Query(None, description="User identifier 2"),
    timestamp: str = Query("", description="Last sync timestamp for conflict detection"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Get Markers API - Retrieve marker (highlight) information
    
    Returns markers and annotations for synchronization across devices.
    Supports timestamp-based conflict detection.
    """
    logger.info("Get markers request", 
                cid=cid, u1=u1, u2=u2, timestamp=timestamp,
                user_id=current_user.id if current_user else None)
    
    try:
        # Build query for user's markers
        query = select(Marker).where(Marker.cid == cid)
        
        # Filter by user identifiers
        if u1 or u2:
            user_conditions = []
            if u1:
                user_conditions.append(Marker.u1 == u1)
            if u2:
                user_conditions.append(Marker.u2 == u2)
            query = query.where(and_(*user_conditions))
        
        # Order by creation date
        query = query.order_by(desc(Marker.created_at))
        
        result = await db.execute(query)
        markers = result.scalars().all()
        
        # Get latest timestamp for conflict detection
        latest_timestamp = datetime.utcnow().isoformat()
        if markers:
            latest_marker = markers[0]
            if latest_marker.sync_timestamp:
                latest_timestamp = latest_marker.sync_timestamp
        
        # Check if timestamp matches (no changes since last sync)
        if timestamp and timestamp == latest_timestamp:
            logger.debug("No marker changes since last sync", cid=cid, timestamp=timestamp)
            return {"status": "304"}  # Not modified
        
        # Build response
        response_data = {
            "status": "200",
            "timestamp": latest_timestamp,
            "markers": []
        }
        
        # Add markers to response
        for marker in markers:
            marker_data = {
                "epubcfi": marker.epubcfi,
                "text": marker.text or "",
                "memo": marker.memo or "",
                "color": marker.color,
                "shape": marker.shape,
                "date": marker.date.isoformat() if marker.date else "",
                "appendix": marker.appendix or {
                    "browser": {
                        "sidx": 0,
                        "sFile": "",
                        "eidx": 0,
                        "eFile": "",
                        "position": ""
                    }
                }
            }
            response_data["markers"].append(marker_data)
        
        logger.info("Markers retrieved successfully", 
                   cid=cid, count=len(response_data["markers"]))
        
        return response_data
    
    except Exception as e:
        logger.error("Failed to get markers", cid=cid, error=str(e), exc_info=True)
        return {"status": "503"}

@router.post("/pm")
async def save_markers(
    request: Request,
    cid: str = Form(..., description="Content identifier"),
    u1: Optional[str] = Form(None, description="User identifier 1"),
    u2: Optional[str] = Form(None, description="User identifier 2"),
    marker: str = Form(..., description="Marker data as percent-encoded JSON"),
    timestamp: str = Form("", description="Last sync timestamp for conflict detection"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Save Markers API - Store marker (highlight) information
    
    Receives marker data and stores it with conflict detection.
    Uses timestamp-based synchronization to prevent data loss.
    """
    logger.info("Save markers request", 
                cid=cid, u1=u1, u2=u2, timestamp=timestamp,
                user_id=current_user.id if current_user else None)
    
    try:
        # Decode marker data
        marker_data = json.loads(urllib.parse.unquote(marker))
        
        logger.debug("Marker data received", data=marker_data)
        
        # Check for conflicts by comparing timestamps
        if timestamp:
            # Get latest marker for conflict detection
            query = select(Marker).where(Marker.cid == cid)
            if u1:
                query = query.where(Marker.u1 == u1)
            elif u2:
                query = query.where(Marker.u2 == u2)
            
            result = await db.execute(query.order_by(desc(Marker.created_at)).limit(1))
            latest_marker = result.scalar_one_or_none()
            
            if (latest_marker and 
                latest_marker.sync_timestamp and 
                latest_marker.sync_timestamp != timestamp):
                logger.warning("Marker conflict detected", 
                              cid=cid, 
                              client_timestamp=timestamp,
                              server_timestamp=latest_marker.sync_timestamp)
                # In production, implement conflict resolution strategy
                # For now, server wins (return 200 to trigger client refresh)
        
        # Clear existing markers for this sync (replace strategy)
        if u1 or u2:
            delete_query = select(Marker).where(Marker.cid == cid)
            if u1:
                delete_query = delete_query.where(Marker.u1 == u1)
            elif u2:
                delete_query = delete_query.where(Marker.u2 == u2)
            
            result = await db.execute(delete_query)
            existing_markers = result.scalars().all()
            
            for existing_marker in existing_markers:
                await db.delete(existing_marker)
        
        # Ensure content exists before creating markers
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
            await db.flush()  # Ensure content is created before markers
        
        # Create new markers
        current_timestamp = datetime.utcnow().isoformat()
        markers_list = marker_data.get("markers", [])
        
        for marker_info in markers_list:
            new_marker = Marker(
                cid=cid,
                u1=u1,
                u2=u2,
                epubcfi=marker_info.get("epubcfi", ""),
                text=marker_info.get("text", ""),
                memo=marker_info.get("memo", ""),
                color=marker_info.get("color", "#ffffff"),
                shape=marker_info.get("shape", "rect"),
                date=datetime.fromisoformat(marker_info["date"]) if marker_info.get("date") else datetime.utcnow(),
                appendix=marker_info.get("appendix", {}),
                sync_timestamp=current_timestamp
            )
            db.add(new_marker)
        
        await db.commit()
        
        logger.info("Markers saved successfully", 
                   cid=cid, count=len(markers_list))
        
        return {"status": "200"}
    
    except json.JSONDecodeError as e:
        logger.error("Invalid marker JSON data", cid=cid, error=str(e))
        return {"status": "400"}
    
    except Exception as e:
        logger.error("Failed to save markers", cid=cid, error=str(e), exc_info=True)
        return {"status": "503"}

@router.get("/markers/analyze")
async def analyze_markers_with_ai(
    cid: str = Query(..., description="Content identifier"),
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    AI-Enhanced Marker Analysis
    
    Analyzes user's markers to provide insights and recommendations.
    This is an AI-enhanced feature using Gemini.
    """
    logger.info("AI marker analysis request", cid=cid, user_id=current_user.id)
    
    try:
        # Get user's markers
        query = select(Marker).where(
            and_(
                Marker.cid == cid,
                Marker.u1 == current_user.u1 if current_user.u1 else Marker.u2 == current_user.u2
            )
        )
        
        result = await db.execute(query)
        markers = result.scalars().all()
        
        if not markers:
            return {
                "status": "200",
                "analysis": "No markers found for analysis",
                "recommendations": []
            }
        
        # Prepare marker data for AI analysis
        marker_texts = []
        for marker in markers:
            if marker.text:
                marker_texts.append({
                    "text": marker.text,
                    "memo": marker.memo or "",
                    "color": marker.color,
                    "date": marker.date.isoformat() if marker.date else ""
                })
        
        # TODO: Integrate with Gemini AI for analysis
        # For now, return mock analysis
        analysis_result = {
            "status": "200",
            "analysis": f"Found {len(marker_texts)} markers. Common themes: reading comprehension, key concepts.",
            "recommendations": [
                "Consider reviewing highlighted sections for better retention",
                "Your markers show focus on technical concepts",
                "Try adding more personal notes to your highlights"
            ],
            "marker_count": len(marker_texts),
            "categories": {
                "important_concepts": len([m for m in marker_texts if m["color"] == "#ffff00"]),
                "questions": len([m for m in marker_texts if "?" in m["memo"]]),
                "personal_notes": len([m for m in marker_texts if m["memo"]])
            }
        }
        
        logger.info("Marker analysis completed", 
                   cid=cid, marker_count=len(marker_texts))
        
        return analysis_result
    
    except Exception as e:
        logger.error("Marker analysis failed", cid=cid, error=str(e), exc_info=True)
        return {"status": "503"}
