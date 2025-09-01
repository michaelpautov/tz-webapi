import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from src.main import app
from src.database.connection import get_db_session, init_database
from src.models import Content, Bookmark, Marker, User

# Test client
client = TestClient(app)

class TestPublusAPI:
    """Test suite for PUBLUS WebAPI endpoints"""
    
    @pytest.fixture(autouse=True)
    async def setup_database(self):
        """Setup test database"""
        await init_database()
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "PUBLUS AI Reader API"
    
    def test_content_authorization_trial(self):
        """Test content authorization for trial reading"""
        response = client.get("/c?cid=test_content&lin=1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "url" in data
        assert data["lin"] == 1
        assert "lp" in data  # Last page for trial
    
    def test_content_authorization_normal_unauthorized(self):
        """Test content authorization for normal reading without auth"""
        response = client.get("/c?cid=test_content&lin=0")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "403"  # Access denied without auth
    
    def test_trial_page_authorization(self):
        """Test trial page authorization"""
        # First authorize content
        client.get("/c?cid=test_trial&lin=1")
        
        # Test page within limit
        response = client.get("/lc?cid=test_trial&pn=10")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        
        # Test page beyond limit
        response = client.get("/lc?cid=test_trial&pn=100")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "403"  # Beyond trial limit
    
    def test_bookmark_synchronization(self):
        """Test bookmark get/save cycle"""
        # Get initial bookmarks (should be empty)
        response = client.get("/gb?cid=test_bookmarks&u1=test_user")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert len(data["bookmarks"]) == 0
        
        # Save bookmarks
        import json
        import urllib.parse
        
        bookmark_data = {
            "date": "2024-01-01T12:00:00+00:00",
            "position": "chapter1.xhtml#page10",
            "pr": 50,
            "type": "epub",
            "finished": 0,
            "bookmark_suffix_max": 2,
            "bookmarks": [
                {
                    "position": "chapter1.xhtml#page5",
                    "label": "Page 5",
                    "date": "2024-01-01T11:00:00+00:00",
                    "name": "テストしおり1"
                }
            ]
        }
        
        encoded_bookmark = urllib.parse.quote(json.dumps(bookmark_data))
        
        response = client.post("/pb", data={
            "cid": "test_bookmarks",
            "u1": "test_user",
            "bookmark": encoded_bookmark,
            "timestamp": ""
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        
        # Verify bookmarks were saved
        response = client.get("/gb?cid=test_bookmarks&u1=test_user")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert len(data["bookmarks"]) == 1
        assert data["bookmarks"][0]["name"] == "テストしおり1"
    
    def test_marker_synchronization(self):
        """Test marker get/save cycle"""
        # Get initial markers (should be empty)
        response = client.get("/gm?cid=test_markers&u1=test_user")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert len(data["markers"]) == 0
        
        # Save markers
        import json
        import urllib.parse
        
        marker_data = {
            "markers": [
                {
                    "epubcfi": "epubcfi(/6/4!/4/2/2/2[chapter1]/2,/1:0,/1:10)",
                    "text": "重要なポイント",
                    "memo": "これは覚えておくべき内容",
                    "color": "#ffff00",
                    "shape": "rect",
                    "date": "2024-01-01T12:30:00+00:00",
                    "appendix": {
                        "browser": {
                            "sidx": 10,
                            "sFile": "chapter1.xhtml",
                            "eidx": 20,
                            "eFile": "chapter1.xhtml",
                            "position": "10,20"
                        }
                    }
                }
            ]
        }
        
        encoded_marker = urllib.parse.quote(json.dumps(marker_data))
        
        response = client.post("/pm", data={
            "cid": "test_markers",
            "u1": "test_user",
            "marker": encoded_marker,
            "timestamp": ""
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        
        # Verify markers were saved
        response = client.get("/gm?cid=test_markers&u1=test_user")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert len(data["markers"]) == 1
        assert data["markers"][0]["text"] == "重要なポイント"
    
    def test_cfi_functions(self):
        """Test CFI-related functions"""
        # Test page from CFI
        response = client.get("/pfc?cid=test_cfi&cfi=epubcfi(/6/4!/4/2/2/2[chapter1]/2)")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "file" in data
        assert "page" in data
        
        # Test region from CFI
        response = client.get("/ric?cid=test_cfi&cfi=epubcfi(/6/4!/4/2/2/2[chapter1]/2)")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "sidx" in data
        assert "eidx" in data
        
        # Test CFI from region
        response = client.get("/cri?cid=test_cfi&file=chapter1.xhtml&sidx=10&eidx=20")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "cfi" in data
        assert "text" in data
    
    def test_content_search(self):
        """Test content search functionality"""
        response = client.post("/s", data={
            "cid": "test_search",
            "text": "important",
            "u1": "test_user"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "hits" in data
        assert len(data["hits"]) > 0
        
        # Verify search result structure
        hit = data["hits"][0]
        assert "main_text" in hit
        assert "text" in hit["main_text"]
        assert "cfi" in hit["main_text"]
    
    def test_social_features(self):
        """Test social sharing features"""
        # Test Twitter message
        response = client.get("/tm?cid=test_social&lin=1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "msg" in data
        
        # Test Facebook message
        response = client.get("/fm?cid=test_social&lin=1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "msg" in data
        assert "app_id" in data["msg"]
    
    def test_end_page_info(self):
        """Test end page information"""
        # Test trial mode
        response = client.get("/lpi?cid=test_endpage&lin=1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "url" in data  # Purchase URL for trial
        assert "tw" in data   # Twitter message
        assert "fb" in data   # Facebook params
        
        # Test normal mode
        response = client.get("/lpi?cid=test_endpage&lin=0")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "url" in data  # Next volume URL for purchased
    
    def test_ai_enhanced_search(self):
        """Test AI-enhanced search features"""
        response = client.post("/search/ai", data={
            "cid": "test_ai_search",
            "text": "machine learning"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "hits" in data
        assert "ai_insights" in data
    
    def test_monitoring_endpoints(self):
        """Test monitoring and observability endpoints"""
        # Test metrics endpoint
        response = client.get("/monitoring/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "metrics" in data
        
        # Test detailed health
        response = client.get("/monitoring/health/detailed")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "200"
        assert "health" in data
        assert "overall_status" in data["health"]
    
    def test_error_handling(self):
        """Test error handling and status codes"""
        # Test 404 for non-existent endpoint
        response = client.get("/nonexistent")
        assert response.status_code == 404
        
        # Test 400 for invalid parameters
        response = client.get("/c")  # Missing required cid parameter
        assert response.status_code == 422  # FastAPI validation error
        
        # Test 401 for protected endpoints
        response = client.get("/ai/recommendations?cid=test")
        assert response.status_code == 401
    
    def test_security_headers(self):
        """Test security headers are present"""
        response = client.get("/health")
        assert response.status_code == 200
        
        headers = response.headers
        
        # Check security headers
        assert "x-frame-options" in headers
        assert "x-content-type-options" in headers
        assert "x-xss-protection" in headers
        assert "content-security-policy" in headers
        
        # Check PUBLUS-specific headers
        assert "x-publus-api-version" in headers
    
    def test_cors_configuration(self):
        """Test CORS headers for cross-domain requests"""
        response = client.get("/health", headers={
            "Origin": "https://reader.example.com"
        })
        assert response.status_code == 200
        
        headers = response.headers
        assert "access-control-allow-origin" in headers

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
