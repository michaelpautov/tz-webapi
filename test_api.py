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
    
    # Test rate limiting headers
    response = client.get("/health")
    headers = dict(response.headers)
    rate_limit_headers = {k: v for k, v in headers.items() if 'ratelimit' in k.lower()}
    print(f"Rate limit headers: {rate_limit_headers}")
    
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
