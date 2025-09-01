from typing import Optional
from fastapi import APIRouter, Depends, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession
from src.database.connection import get_db_session
from src.models.user import User
from src.services.auth import get_current_user
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="", tags=["Social Features"])

@router.get("/tm")
async def get_twitter_message(
    cid: str = Query(..., description="Content identifier"),
    u1: Optional[str] = Query(None, description="User identifier 1"),
    u2: Optional[str] = Query(None, description="User identifier 2"),
    lin: int = Query(0, description="Reading mode: 0=normal, 1=trial"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Twitter Message API - Get message for Twitter posting
    
    Returns pre-configured message for Twitter sharing.
    """
    logger.info("Twitter message request", cid=cid, lin=lin)
    
    try:
        # Generate Twitter message based on content and reading mode
        if lin == 1:  # Trial reading
            message = f"試し読み中: {cid} - 続きが気になる！ #PUBLUS #電子書籍"
        else:  # Normal reading
            message = f"読書中: {cid} - 面白い内容です！ #PUBLUS #読書記録"
        
        response = {
            "status": "200",
            "msg": message
        }
        
        logger.info("Twitter message generated", cid=cid, message_length=len(message))
        return response
    
    except Exception as e:
        logger.error("Twitter message generation failed", cid=cid, error=str(e))
        return {"status": "503"}

@router.get("/fm")
async def get_facebook_message(
    cid: str = Query(..., description="Content identifier"),
    u1: Optional[str] = Query(None, description="User identifier 1"),
    u2: Optional[str] = Query(None, description="User identifier 2"),
    lin: int = Query(0, description="Reading mode: 0=normal, 1=trial"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Facebook Message API - Get parameters for Facebook posting
    
    Returns Facebook sharing parameters according to Facebook API requirements.
    Note: Facebook doesn't allow setting post messages directly due to their policies.
    """
    logger.info("Facebook message request", cid=cid, lin=lin)
    
    try:
        # Generate Facebook sharing parameters
        # Note: Facebook policies prevent setting message text directly
        
        base_url = "https://publus-reader.example.com"
        content_url = f"{base_url}/content/{cid}"
        
        if lin == 1:  # Trial reading
            fb_params = (
                f"?app_id=123456789"
                f"&link={content_url}"
                f"&name=試し読み: {cid}"
                f"&caption=PUBLUS Reader"
                f"&description=電子書籍の試し読みをしています"
            )
        else:  # Normal reading
            fb_params = (
                f"?app_id=123456789"
                f"&link={content_url}"
                f"&name=読書記録: {cid}"
                f"&caption=PUBLUS Reader"
                f"&description=面白い本を読んでいます"
            )
        
        response = {
            "status": "200",
            "msg": fb_params
        }
        
        logger.info("Facebook parameters generated", cid=cid)
        return response
    
    except Exception as e:
        logger.error("Facebook parameters generation failed", cid=cid, error=str(e))
        return {"status": "503"}

@router.get("/lpi")
async def get_end_page_info(
    cid: str = Query(..., description="Content identifier"),
    u1: Optional[str] = Query(None, description="User identifier 1"),
    u2: Optional[str] = Query(None, description="User identifier 2"),
    lin: int = Query(0, description="Reading mode: 0=normal, 1=trial"),
    db: AsyncSession = Depends(get_db_session),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    End Page Info API - Get information for end page dialog
    
    Returns URLs and content for the end-of-book dialog.
    Different content for trial vs. purchased books.
    """
    logger.info("End page info request", cid=cid, lin=lin)
    
    try:
        # Generate end page content based on reading mode
        if lin == 1:  # Trial reading
            response = {
                "status": "200",
                "url": f"https://store.example.com/purchase/{cid}",  # Purchase page
                "tw": f"この本の続きが読みたい！ {cid} #PUBLUS",
                "fb": f"?app_id=123456789&link=https://store.example.com/{cid}&name=続きを読む",
                "link1": f"https://store.example.com/series/{cid}",  # Series page
                "link2": f"https://store.example.com/author/{cid}",  # Author page
                "iframe": "invisible"  # No iframe for trial
            }
        else:  # Normal reading (purchased)
            response = {
                "status": "200",
                "url": f"https://store.example.com/series/{cid}/next",  # Next volume
                "tw": f"読了！ {cid} 面白かった！ #PUBLUS #読書完了",
                "fb": f"?app_id=123456789&link=https://publus-reader.example.com/{cid}&name=読了記録",
                "link1": f"https://store.example.com/recommendations/{cid}",  # Recommendations
                "link2": f"https://store.example.com/reviews/{cid}",  # Reviews
                "iframe": f"https://widgets.example.com/reading-stats/{cid}"  # Reading stats widget
            }
        
        logger.info("End page info generated", cid=cid, reading_mode="trial" if lin == 1 else "normal")
        return response
    
    except Exception as e:
        logger.error("End page info generation failed", cid=cid, error=str(e))
        return {"status": "503"}
