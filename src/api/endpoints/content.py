from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.database.connection import get_db_session
from src.models.content import Content
from src.models.user import User
from src.services.auth import get_current_user
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="", tags=["Content Authorization"])

@router.get("/c")
async def authorize_content(
    request: Request,
    cid: str = Query(..., description="Content identifier"),
    u1: Optional[str] = Query(None, description="User identifier 1"),
    u2: Optional[str] = Query(None, description="User identifier 2"),
    lin: int = Query(0, description="Reading mode: 0=normal, 1=trial"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Content Authorization API - Core PUBLUS endpoint
    
    Authorizes content access and returns content metadata.
    This is the main entry point for the PUBLUS Reader.
    """
    logger.info("Content authorization request", 
                cid=cid, u1=u1, u2=u2, lin=lin, 
                user_id=current_user.id if current_user else None)
    
    try:
        # Get or create content record
        result = await db.execute(select(Content).where(Content.cid == cid))
        content = result.scalar_one_or_none()
        
        if not content:
            # Create new content record with basic info
            content = Content(
                cid=cid,
                title=f"Content {cid}",  # Default title, should be updated
                content_type=0,  # Default to EPUB reflowable
                url=f"https://storage.googleapis.com/publus-content/{cid}/content.epub",
                is_trial=(lin == 1),
                last_page=None if lin == 0 else 50  # Default trial limit
            )
            db.add(content)
            await db.commit()
            await db.refresh(content)
            logger.info("New content created", cid=cid)
        
        # Check access permissions
        has_access = await _check_content_access(content, current_user, lin)
        
        if not has_access:
            logger.warning("Content access denied", 
                          cid=cid, user_id=current_user.id if current_user else None)
            return {"status": "403"}
        
        # Build response according to PUBLUS specification
        response_data = {
            "status": "200",
            "url": content.url,
        }
        
        # Add optional fields based on content and request
        if content.title:
            response_data["cti"] = content.title
        
        if lin == 1 and content.last_page:  # Trial reading
            response_data["lp"] = content.last_page
        
        response_data["cty"] = content.content_type
        response_data["lin"] = lin
        
        if content.forced_vertical_scroll:
            response_data["sd"] = 1
        
        if content.auth_info:
            response_data["auth_info"] = content.auth_info
        
        if content.tracking_barcode:
            response_data["tri"] = content.tracking_barcode
        
        logger.info("Content authorization successful", 
                   cid=cid, response_status=response_data["status"])
        
        return response_data
    
    except Exception as e:
        logger.error("Content authorization failed", 
                    cid=cid, error=str(e), exc_info=True)
        return {"status": "503"}  # System error per PUBLUS spec

async def _check_content_access(
    content: Content, 
    user: Optional[User], 
    reading_mode: int
) -> bool:
    """
    Check if user has access to content
    
    In a real implementation, this would check:
    - User subscription status
    - Content ownership
    - Trial reading limits
    - Geographic restrictions
    """
    
    # For demo purposes, allow access to all content
    # In production, implement proper access control logic
    
    if reading_mode == 1:  # Trial reading
        # Always allow trial reading
        return True
    
    if user:
        # Authenticated users have access
        return True
    
    # For demo: Allow anonymous access to normal content too
    # In production: return reading_mode == 1
    return True  # Demo mode - allow all access

@router.get("/lc")
async def authorize_trial_page(
    cid: str = Query(..., description="Content identifier"),
    u1: Optional[str] = Query(None, description="User identifier 1"),
    u2: Optional[str] = Query(None, description="User identifier 2"),
    pn: int = Query(..., description="Page number"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Trial Page Authorization API
    
    Validates if a specific page can be accessed in trial reading mode.
    Called for each page navigation in trial mode.
    """
    logger.debug("Trial page authorization", 
                cid=cid, page=pn, user_id=current_user.id if current_user else None)
    
    try:
        # Get content info
        result = await db.execute(select(Content).where(Content.cid == cid))
        content = result.scalar_one_or_none()
        
        if not content:
            return {"status": "404"}
        
        # Check if page is within trial limits
        if content.last_page and pn > content.last_page:
            logger.info("Trial page limit exceeded", 
                       cid=cid, page=pn, limit=content.last_page)
            return {"status": "403"}  # Access denied - beyond trial limit
        
        return {"status": "200"}
    
    except Exception as e:
        logger.error("Trial page authorization failed", 
                    cid=cid, page=pn, error=str(e))
        return {"status": "503"}
