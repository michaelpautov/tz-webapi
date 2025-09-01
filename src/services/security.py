import hashlib
import secrets
import base64
import time
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from src.config import get_settings
import structlog

logger = structlog.get_logger(__name__)

class SecurityService:
    """Security utilities and compliance features"""
    
    def __init__(self):
        self.settings = get_settings()
        self._encryption_key = None
    
    def get_encryption_key(self) -> bytes:
        """Get or generate encryption key for sensitive data"""
        if self._encryption_key is None:
            # In production, load from Secret Manager
            key_material = self.settings.secret_key.encode()
            self._encryption_key = base64.urlsafe_b64encode(
                hashlib.sha256(key_material).digest()
            )
        return self._encryption_key
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """Encrypt sensitive data like user identifiers"""
        try:
            fernet = Fernet(self.get_encryption_key())
            encrypted_data = fernet.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted_data).decode()
        except Exception as e:
            logger.error("Data encryption failed", error=str(e))
            raise
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        try:
            fernet = Fernet(self.get_encryption_key())
            decoded_data = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted_data = fernet.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            logger.error("Data decryption failed", error=str(e))
            raise
    
    def generate_secure_token(self, length: int = 32) -> str:
        """Generate cryptographically secure random token"""
        return secrets.token_urlsafe(length)
    
    def hash_content_id(self, content_id: str, user_id: str) -> str:
        """Create secure hash for content access validation"""
        combined = f"{content_id}:{user_id}:{self.settings.secret_key}"
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def validate_content_access_token(
        self, 
        content_id: str, 
        user_id: str, 
        provided_hash: str
    ) -> bool:
        """Validate content access token"""
        expected_hash = self.hash_content_id(content_id, user_id)
        return secrets.compare_digest(expected_hash, provided_hash)
    
    def sanitize_user_input(self, user_input: str, max_length: int = 1000) -> str:
        """Sanitize user input to prevent injection attacks"""
        # Remove potentially dangerous characters
        sanitized = user_input.replace('<', '&lt;').replace('>', '&gt;')
        sanitized = sanitized.replace('"', '&quot;').replace("'", '&#x27;')
        sanitized = sanitized.replace('&', '&amp;')
        
        # Truncate to max length
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized
    
    def audit_log(
        self,
        action: str,
        user_id: Optional[str],
        content_id: Optional[str],
        details: Optional[Dict[str, Any]] = None
    ):
        """Create audit log entry for compliance"""
        audit_entry = {
            "action": action,
            "user_id": user_id,
            "content_id": content_id,
            "timestamp": datetime.utcnow().isoformat(),
            "details": details or {},
            "ip_address": "masked_for_privacy",  # Would get from request
            "user_agent": "masked_for_privacy"   # Would get from request
        }
        
        # In production, send to dedicated audit logging system
        logger.info("Audit log entry", **audit_entry)
    
    def check_rate_limit_compliance(
        self,
        user_id: str,
        action: str,
        limit_per_hour: int = 100
    ) -> bool:
        """Check if user action complies with rate limits"""
        # Simplified rate limiting check
        # In production, use Redis with sliding window
        
        current_hour = int(time.time() // 3600)
        key = f"rate_limit:{user_id}:{action}:{current_hour}"
        
        # Would check Redis counter here
        # For demo, always allow
        return True
    
    def generate_privacy_report(self, user_id: str) -> Dict[str, Any]:
        """Generate privacy compliance report for user data"""
        # GDPR/CCPA compliance report
        report = {
            "user_id": user_id,
            "data_collected": [
                "reading_positions",
                "bookmarks", 
                "highlights_and_annotations",
                "reading_preferences",
                "usage_analytics"
            ],
            "data_retention_days": 365,
            "data_sharing": "none",
            "user_rights": [
                "data_access",
                "data_deletion", 
                "data_portability",
                "consent_withdrawal"
            ],
            "compliance_frameworks": ["GDPR", "CCPA"],
            "generated_at": datetime.utcnow().isoformat()
        }
        
        logger.info("Privacy report generated", user_id=user_id)
        return report

# Global security service instance
security_service = SecurityService()

def get_security_service() -> SecurityService:
    """Dependency injection for security service"""
    return security_service
