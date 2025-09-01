#!/usr/bin/env python3
"""
Simple API test script to verify PUBLUS endpoints work
"""
import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.main import app
from src.database.connection import init_database
from fastapi.testclient import TestClient

async def test_setup():
    """Initialize database for testing"""
    try:
        await init_database()
        print("✅ Database initialized")
        return True
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

def test_endpoints():
    """Test API endpoints"""
    client = TestClient(app)
    
    # Test health endpoint
    response = client.get("/health")
    print(f"Health check: {response.status_code} - {response.json()}")
    
    # Test root endpoint
    response = client.get("/")
    print(f"Root endpoint: {response.status_code} - {response.json()}")
    
    # Test content authorization (trial mode)
    response = client.get("/c?cid=test123&lin=1")
    print(f"Content auth (trial): {response.status_code} - {response.json()}")
    
    # Test content authorization (normal mode)
    response = client.get("/c?cid=test123&lin=0")
    print(f"Content auth (normal): {response.status_code} - {response.json()}")
    
    # Test trial page authorization
    response = client.get("/lc?cid=test123&pn=10")
    print(f"Trial page auth: {response.status_code} - {response.json()}")
    
    # Test bookmark synchronization
    print("\n📚 Testing Bookmark Synchronization:")
    
    # Get bookmarks (should be empty initially)
    response = client.get("/gb?cid=test123&u1=testuser")
    print(f"Get bookmarks (empty): {response.status_code} - {response.json()}")
    
    # Save bookmarks
    bookmark_data = {
        "date": "2024-01-01T12:00:00+00:00",
        "position": "chapter1.xhtml#page10",
        "pr": 25,
        "type": "epub",
        "finished": 0,
        "bookmark_suffix_max": 2,
        "bookmarks": [
            {
                "position": "chapter1.xhtml#page5",
                "label": "Page 5",
                "date": "2024-01-01T11:00:00+00:00",
                "name": "しおり1"
            }
        ]
    }
    
    import json
    import urllib.parse
    encoded_bookmark = urllib.parse.quote(json.dumps(bookmark_data))
    
    response = client.post("/pb", data={
        "cid": "test123",
        "u1": "testuser",
        "bookmark": encoded_bookmark,
        "timestamp": ""
    })
    print(f"Save bookmarks: {response.status_code} - {response.json()}")
    
    # Get bookmarks again (should have data now)
    response = client.get("/gb?cid=test123&u1=testuser")
    print(f"Get bookmarks (with data): {response.status_code}")
    
    # Test marker synchronization
    print("\n🎨 Testing Marker Synchronization:")
    
    # Get markers (should be empty initially)
    response = client.get("/gm?cid=test123&u1=testuser")
    print(f"Get markers (empty): {response.status_code} - {response.json()}")
    
    # Save markers
    marker_data = {
        "markers": [
            {
                "epubcfi": "epubcfi(/6/4!/4/2/2/2[chapter1]/2,/1:0,/1:10)",
                "text": "Important concept here",
                "memo": "This is a key point to remember",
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
        "cid": "test123",
        "u1": "testuser",
        "marker": encoded_marker,
        "timestamp": ""
    })
    print(f"Save markers: {response.status_code} - {response.json()}")
    
    # Get markers again (should have data now)
    response = client.get("/gm?cid=test123&u1=testuser")
    print(f"Get markers (with data): {response.status_code}")
    
    # Test rate limiting headers
    response = client.get("/health")
    headers = dict(response.headers)
    rate_limit_headers = {k: v for k, v in headers.items() if 'ratelimit' in k.lower()}
    print(f"\n⚡ Rate limit headers: {rate_limit_headers}")
    
    return True

async def main():
    """Main test function"""
    print("🚀 Testing PUBLUS AI Reader API")
    print("=" * 50)
    
    # Initialize database
    db_ok = await test_setup()
    if not db_ok:
        return
    
    # Test endpoints
    print("\n📡 Testing API endpoints:")
    test_endpoints()
    
    print("\n✅ All tests completed!")

if __name__ == "__main__":
    asyncio.run(main())
