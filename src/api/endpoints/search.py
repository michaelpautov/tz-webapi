from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Request, Query, Form
from sqlalchemy.ext.asyncio import AsyncSession
from src.database.connection import get_db_session
from src.models.user import User
from src.services.auth import get_current_user
from src.services.ai_search import ai_search_service
from src.config import get_settings
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="", tags=["Content Search"])

@router.post("/s")
async def search_content(
    request: Request,
    cid: str = Form(..., description="Content identifier"),
    text: str = Form(..., description="Search text"),
    u1: Optional[str] = Form(None, description="User identifier 1"),
    u2: Optional[str] = Form(None, description="User identifier 2"),
    lin: int = Form(0, description="Reading mode: 0=normal, 1=trial"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Content Search API - Search within content
    
    Performs full-text search within EPUB content.
    Returns search results with CFI positions and highlighted text.
    """
    logger.info("Content search request", 
                cid=cid, search_text=text, 
                user_id=current_user.id if current_user else None)
    
    try:
        # In production, this would:
        # 1. Parse EPUB content and build search index
        # 2. Perform full-text search with relevance scoring
        # 3. Generate accurate CFI positions for results
        # 4. Use Gemini AI for semantic search enhancement
        
        # For demo, return mock search results
        search_results = []
        
        # Simulate finding the search term in different locations
        if text.lower() in ["rain", "雨", "weather"]:
            search_results = [
                {
                    "main_text": {
                        "text": f"Today is <em>{text}</em> and cloudy weather continues.",
                        "cfi": "epubcfi(/6/4!/4/2/2/2[chapter1]/2,/1:15,/1:25)"
                    }
                },
                {
                    "main_text": {
                        "text": f"The <em>{text}</em> started early in the morning.",
                        "cfi": "epubcfi(/6/6!/4/2/2/4[chapter2]/1,/1:5,/1:15)"
                    }
                }
            ]
        elif text.lower() in ["concept", "idea", "important"]:
            search_results = [
                {
                    "main_text": {
                        "text": f"This is an <em>{text}</em> that requires careful consideration.",
                        "cfi": "epubcfi(/6/8!/4/2/2/6[chapter3]/3,/1:12,/1:22)"
                    }
                }
            ]
        else:
            # Generic search result
            search_results = [
                {
                    "main_text": {
                        "text": f"Found reference to <em>{text}</em> in the document.",
                        "cfi": "epubcfi(/6/4!/4/2/2/2[chapter1]/1,/1:0,/1:10)"
                    }
                }
            ]
        
        response = {
            "status": "200",
            "hits": search_results
        }
        
        logger.info("Content search completed", 
                   cid=cid, search_text=text, results_count=len(search_results))
        
        return response
    
    except Exception as e:
        logger.error("Content search failed", cid=cid, search_text=text, error=str(e), exc_info=True)
        return {"status": "503"}

@router.post("/search/ai")
async def ai_enhanced_search(
    request: Request,
    cid: str = Form(..., description="Content identifier"),
    text: str = Form(..., description="Search text"),
    u1: Optional[str] = Form(None, description="User identifier 1"),
    u2: Optional[str] = Form(None, description="User identifier 2"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    AI-Enhanced Content Search
    
    Uses Gemini AI for semantic search and context understanding.
    Returns enhanced search results with AI-generated summaries.
    """
    settings = get_settings()
    
    # Check if AI search is enabled
    if not settings.enable_ai_search:
        # Fallback to regular search
        return await search_content(request, cid, text, u1, u2, 0, db, current_user)
    
    logger.info("AI-enhanced search request", 
                cid=cid, search_text=text,
                user_id=current_user.id if current_user else None)
    
    try:
        # Use AI search service
        ai_results = await ai_search_service.semantic_search(
            content_id=cid,
            query=text,
            max_results=10
        )
        
        logger.info("AI-enhanced search completed", 
                   cid=cid, search_text=text, 
                   results_count=len(ai_results.get("hits", [])))
        
        return ai_results
    
    except Exception as e:
        logger.error("AI-enhanced search failed", cid=cid, search_text=text, error=str(e), exc_info=True)
        return {"status": "503"}
