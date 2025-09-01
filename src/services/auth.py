from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.config import get_settings
from src.database.connection import get_db_session
from src.models.user import User
import structlog

logger = structlog.get_logger(__name__)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT Bearer token scheme
security = HTTPBearer(auto_error=False)

class AuthService:
    """Authentication and authorization service"""
    
    def __init__(self):
        self.settings = get_settings()
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.settings.jwt_expire_minutes)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode, 
            self.settings.jwt_secret_key, 
            algorithm=self.settings.jwt_algorithm
        )
        
        logger.info("Access token created", user_data=data, expires_at=expire)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(
                token, 
                self.settings.jwt_secret_key, 
                algorithms=[self.settings.jwt_algorithm]
            )
            return payload
        except JWTError as e:
            logger.warning("Token verification failed", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        return pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return pwd_context.verify(plain_password, hashed_password)
    
    def extract_user_identifiers(self, request: Request) -> Dict[str, Optional[str]]:
        """Extract user identifiers from cookies (u1, u2) as per PUBLUS spec"""
        u1 = request.cookies.get("u1")
        u2 = request.cookies.get("u2")
        
        logger.debug("User identifiers extracted", u1=u1, u2=u2)
        return {"u1": u1, "u2": u2}
    
    async def get_or_create_user(self, db: AsyncSession, u1: Optional[str], u2: Optional[str]) -> Optional[User]:
        """Get or create user based on identifiers"""
        if not u1 and not u2:
            return None
        
        # Try to find existing user
        query = select(User)
        if u1:
            query = query.where(User.u1 == u1)
        elif u2:
            query = query.where(User.u2 == u2)
        
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        
        if not user and (u1 or u2):
            # Create new user
            user_id = u1 or u2 or f"user_{datetime.utcnow().timestamp()}"
            user = User(
                id=user_id,
                u1=u1,
                u2=u2,
                last_login=datetime.utcnow().isoformat()
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            
            logger.info("New user created", user_id=user_id, u1=u1, u2=u2)
        elif user:
            # Update last login
            user.last_login = datetime.utcnow().isoformat()
            await db.commit()
            
            logger.debug("User login updated", user_id=user.id)
        
        return user

# Global auth service instance
auth_service = AuthService()

async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db_session)
) -> Optional[User]:
    """Get current user from token or cookies"""
    
    # First try JWT token authentication
    if credentials:
        try:
            payload = auth_service.verify_token(credentials.credentials)
            user_id = payload.get("sub")
            if user_id:
                result = await db.execute(select(User).where(User.id == user_id))
                user = result.scalar_one_or_none()
                if user:
                    logger.debug("User authenticated via JWT", user_id=user_id)
                    return user
        except HTTPException:
            pass  # Fall through to cookie authentication
    
    # Fall back to cookie-based authentication (PUBLUS spec)
    user_identifiers = auth_service.extract_user_identifiers(request)
    user = await auth_service.get_or_create_user(
        db, 
        user_identifiers["u1"], 
        user_identifiers["u2"]
    )
    
    if user:
        logger.debug("User authenticated via cookies", user_id=user.id)
    
    return user

async def get_current_user_required(
    current_user: Optional[User] = Depends(get_current_user)
) -> User:
    """Get current user (required - raises exception if not authenticated)"""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    return current_user

def create_user_token(user: User) -> str:
    """Create JWT token for user"""
    token_data = {
        "sub": user.id,
        "u1": user.u1,
        "u2": user.u2,
        "type": "access_token"
    }
    return auth_service.create_access_token(token_data)
