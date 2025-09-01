from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from src.database.connection import get_db_session
from src.models.bookmark import Bookmark
from src.models.marker import Marker
from src.models.user import User
from src.services.auth import get_current_user_required
from src.ml.gemini_client import get_gemini_client
from src.ml.text_processor import text_processor
from src.config import get_settings
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/ai", tags=["AI Features"])

@router.get("/recommendations")
async def get_ai_recommendations(
    cid: str = Query(..., description="Current content identifier"),
    limit: int = Query(5, description="Number of recommendations"),
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user_required)
):
    """
    AI Content Recommendations
    
    Analyzes user's reading patterns and generates personalized recommendations
    using Gemini AI.
    """
    settings = get_settings()
    
    if not settings.enable_recommendations:
        return {"status": "503", "message": "Recommendations disabled"}
    
    logger.info("AI recommendations request", 
                cid=cid, user_id=current_user.id, limit=limit)
    
    try:
        # Get user's reading history
        bookmark_query = select(Bookmark).where(
            and_(
                Bookmark.u1 == current_user.u1 if current_user.u1 else Bookmark.u2 == current_user.u2
            )
        ).limit(20)  # Recent reading history
        
        marker_query = select(Marker).where(
            and_(
                Marker.u1 == current_user.u1 if current_user.u1 else Marker.u2 == current_user.u2
            )
        ).limit(20)  # Recent highlights
        
        bookmark_result = await db.execute(bookmark_query)
        marker_result = await db.execute(marker_query)
        
        bookmarks = bookmark_result.scalars().all()
        markers = marker_result.scalars().all()
        
        # Analyze reading patterns
        reading_patterns = text_processor.extract_reading_patterns(
            [{"progress_percentage": b.progress_percentage, "finished": b.finished} for b in bookmarks],
            [{"text": m.text, "memo": m.memo, "color": m.color} for m in markers]
        )
        
        # Get Gemini client for AI recommendations
        gemini_client = await get_gemini_client()
        
        # Generate recommendations using AI
        recommendations = await gemini_client.suggest_related_content(
            reading_history=[f"Content {b.cid}" for b in bookmarks[-5:]],  # Recent 5
            current_content=f"Content {cid}",
            user_preferences={
                "engagement_level": reading_patterns["engagement_level"],
                "content_preferences": reading_patterns["preferred_content_types"],
                "reading_frequency": reading_patterns["reading_frequency"]
            }
        )
        
        response = {
            "status": "200",
            "recommendations": recommendations[:limit],
            "user_profile": {
                "reading_patterns": reading_patterns,
                "total_bookmarks": len(bookmarks),
                "total_markers": len(markers),
                "engagement_level": reading_patterns["engagement_level"]
            },
            "generated_at": "2025-01-01T12:00:00Z",
            "model_used": settings.gemini_model_name
        }
        
        logger.info("AI recommendations generated", 
                   user_id=current_user.id,
                   recommendations_count=len(recommendations))
        
        return response
    
    except Exception as e:
        logger.error("AI recommendations failed", 
                    cid=cid, user_id=current_user.id, error=str(e), exc_info=True)
        return {"status": "503"}

@router.post("/analyze/reading-patterns")
async def analyze_reading_patterns(
    request: Request,
    cid: Optional[str] = Query(None, description="Specific content to analyze"),
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user_required)
):
    """
    AI Reading Pattern Analysis
    
    Analyzes user's reading behavior and provides insights
    using machine learning techniques.
    """
    logger.info("Reading pattern analysis request", 
                user_id=current_user.id, cid=cid)
    
    try:
        # Get comprehensive user data
        bookmark_query = select(Bookmark).where(
            and_(
                Bookmark.u1 == current_user.u1 if current_user.u1 else Bookmark.u2 == current_user.u2
            )
        )
        
        marker_query = select(Marker).where(
            and_(
                Marker.u1 == current_user.u1 if current_user.u1 else Marker.u2 == current_user.u2
            )
        )
        
        if cid:  # Analyze specific content
            bookmark_query = bookmark_query.where(Bookmark.cid == cid)
            marker_query = marker_query.where(Marker.cid == cid)
        
        bookmark_result = await db.execute(bookmark_query)
        marker_result = await db.execute(marker_query)
        
        bookmarks = bookmark_result.scalars().all()
        markers = marker_result.scalars().all()
        
        # Extract reading patterns
        patterns = text_processor.extract_reading_patterns(
            [{"progress_percentage": b.progress_percentage, "finished": b.finished, "cid": b.cid} for b in bookmarks],
            [{"text": m.text, "memo": m.memo, "color": m.color, "cid": m.cid} for m in markers]
        )
        
        # Use Gemini for deeper analysis
        gemini_client = await get_gemini_client()
        
        analysis_prompt = f"""
        Analyze this user's reading behavior and provide insights:
        
        Reading patterns: {patterns}
        Total bookmarks: {len(bookmarks)}
        Total markers: {len(markers)}
        
        Provide analysis on:
        1. Reading habits and preferences
        2. Learning style (visual, analytical, etc.)
        3. Engagement patterns
        4. Recommendations for improvement
        5. Optimal reading times/methods
        
        Keep response practical and actionable.
        """
        
        ai_analysis = await gemini_client.generate_content(
            analysis_prompt, 
            max_tokens=600, 
            temperature=0.4
        )
        
        response = {
            "status": "200",
            "analysis": {
                "reading_patterns": patterns,
                "ai_insights": ai_analysis["text"],
                "statistics": {
                    "total_bookmarks": len(bookmarks),
                    "total_markers": len(markers),
                    "unique_content_items": len(set(b.cid for b in bookmarks)),
                    "average_progress": sum(b.progress_percentage or 0 for b in bookmarks) / len(bookmarks) if bookmarks else 0
                },
                "recommendations": [
                    "Continue exploring similar topics",
                    "Try varying your reading schedule",
                    "Consider adding more personal notes to highlights"
                ]
            },
            "generated_at": "2025-01-01T12:00:00Z",
            "scope": f"content:{cid}" if cid else "all_content"
        }
        
        logger.info("Reading pattern analysis completed", 
                   user_id=current_user.id, 
                   content_scope=cid or "all")
        
        return response
    
    except Exception as e:
        logger.error("Reading pattern analysis failed", 
                    user_id=current_user.id, error=str(e), exc_info=True)
        return {"status": "503"}

@router.post("/enhance/markers")
async def enhance_markers_with_ai(
    request: Request,
    cid: str = Query(..., description="Content identifier"),
    marker_ids: Optional[str] = Query(None, description="Comma-separated marker IDs to enhance"),
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user_required)
):
    """
    AI Marker Enhancement
    
    Enhances existing markers with AI-generated descriptions and categorization.
    """
    logger.info("AI marker enhancement request", 
                cid=cid, user_id=current_user.id)
    
    try:
        # Get markers to enhance
        query = select(Marker).where(
            and_(
                Marker.cid == cid,
                Marker.u1 == current_user.u1 if current_user.u1 else Marker.u2 == current_user.u2
            )
        )
        
        if marker_ids:
            # Enhance specific markers
            ids = [int(id.strip()) for id in marker_ids.split(",")]
            query = query.where(Marker.id.in_(ids))
        
        result = await db.execute(query)
        markers = result.scalars().all()
        
        if not markers:
            return {"status": "404", "message": "No markers found"}
        
        # Enhance each marker with AI
        gemini_client = await get_gemini_client()
        enhanced_count = 0
        
        for marker in markers:
            if marker.text and not marker.memo:  # Only enhance empty memos
                try:
                    ai_description = await gemini_client.generate_bookmark_description(
                        marker.text,
                        context=f"EPUB content {cid}"
                    )
                    
                    marker.memo = ai_description
                    enhanced_count += 1
                    
                except Exception as e:
                    logger.warning("Failed to enhance marker", 
                                 marker_id=marker.id, error=str(e))
        
        if enhanced_count > 0:
            await db.commit()
        
        response = {
            "status": "200",
            "enhanced_markers": enhanced_count,
            "total_markers": len(markers),
            "message": f"Enhanced {enhanced_count} markers with AI descriptions"
        }
        
        logger.info("Marker enhancement completed", 
                   cid=cid, enhanced=enhanced_count, total=len(markers))
        
        return response
    
    except Exception as e:
        logger.error("Marker enhancement failed", 
                    cid=cid, error=str(e), exc_info=True)
        return {"status": "503"}
