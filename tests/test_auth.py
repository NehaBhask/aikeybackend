"""
Test authentication endpoints.
"""
import asyncio
import httpx
from loguru import logger

BASE_URL = "http://localhost:8000"


async def test_auth_flow():
    """Complete authentication flow test."""
    async with httpx.AsyncClient() as client:
        
        # 1. Test health
        logger.info("\n=== Testing Health Endpoint ===")
        response = await client.get(f"{BASE_URL}/health")
        logger.info(f"Health: {response.status_code}")
        logger.info(response.json())
        
        # 2. Register user
        logger.info("\n=== Testing Registration ===")
        register_data = {
            "email": "test@aikey.com",
            "password": "SecurePass123",
            "full_name": "Test User",
            "device_name": "Chrome on Windows",
            "device_platform": "web",
            "accept_terms": True,
            "accept_privacy": True
        }
        
        response = await client.post(f"{BASE_URL}/auth/register", json=register_data)
        if response.status_code == 201:
            logger.info("✅ Registration successful")
            auth_data = response.json()
            access_token = auth_data["access_token"]
            refresh_token = auth_data["refresh_token"]
            logger.info(f"User ID: {auth_data['user']['id']}")
            logger.info(f"Access Token: {access_token[:50]}...")
        else:
            logger.error(f"❌ Registration failed: {response.text}")
            return
        
        # 3. Get user info
        logger.info("\n=== Testing /auth/me ===")
        headers = {"Authorization": f"Bearer {access_token}"}
        response = await client.get(f"{BASE_URL}/auth/me", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Got user info")
            logger.info(response.json())
        else:
            logger.error(f"❌ Failed: {response.text}")
        
        # 4. Get sessions
        logger.info("\n=== Testing /auth/sessions ===")
        response = await client.get(f"{BASE_URL}/auth/sessions", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Got sessions")
            logger.info(response.json())
        else:
            logger.error(f"❌ Failed: {response.text}")
        
        # 5. Login from another device
        logger.info("\n=== Testing Login (Desktop) ===")
        login_data = {
            "email": "test@aikey.com",
            "password": "SecurePass123",
            "device_name": "Windows Desktop",
            "device_platform": "desktop"
        }
        
        response = await client.post(f"{BASE_URL}/auth/login", json=login_data)
        if response.status_code == 200:
            logger.info("✅ Login successful")
            login_auth = response.json()
            desktop_token = login_auth["access_token"]
            logger.info(f"Desktop Token: {desktop_token[:50]}...")
        else:
            logger.error(f"❌ Login failed: {response.text}")
            return
        
        # 6. Check sessions (should have 2 now)
        logger.info("\n=== Testing Multiple Sessions ===")
        response = await client.get(f"{BASE_URL}/auth/sessions", headers=headers)
        if response.status_code == 200:
            sessions = response.json()
            logger.info(f"✅ Active sessions: {len(sessions)}")
            for session in sessions:
                logger.info(f"  - {session['device_name']} ({session['device_platform']})")
        
        # 7. Refresh token
        logger.info("\n=== Testing Token Refresh ===")
        refresh_data = {"refresh_token": refresh_token}
        response = await client.post(f"{BASE_URL}/auth/refresh", json=refresh_data)
        if response.status_code == 200:
            logger.info("✅ Token refreshed")
            new_token = response.json()["access_token"]
            logger.info(f"New Token: {new_token[:50]}...")
        else:
            logger.error(f"❌ Refresh failed: {response.text}")
        
        # 8. Logout single device
        logger.info("\n=== Testing Logout (Current Session) ===")
        logout_data = {"all_devices": False}
        response = await client.post(
            f"{BASE_URL}/auth/logout",
            json=logout_data,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Logged out")
            logger.info(response.json())
        else:
            logger.error(f"❌ Logout failed: {response.text}")
        
        # 9. Try to use old token (should fail)
        logger.info("\n=== Testing Invalidated Token ===")
        response = await client.get(f"{BASE_URL}/auth/me", headers=headers)
        if response.status_code == 401:
            logger.info("✅ Token correctly invalidated")
        else:
            logger.error(f"❌ Token still valid (unexpected): {response.status_code}")
        
        # 10. Desktop token should still work
        logger.info("\n=== Testing Desktop Session (Should Still Work) ===")
        desktop_headers = {"Authorization": f"Bearer {desktop_token}"}
        response = await client.get(f"{BASE_URL}/auth/me", headers=desktop_headers)
        if response.status_code == 200:
            logger.info("✅ Desktop session still active")
        else:
            logger.error(f"❌ Desktop session invalid: {response.text}")
        
        # 11. Logout all devices
        logger.info("\n=== Testing Logout All Devices ===")
        logout_all = {"all_devices": True}
        response = await client.post(
            f"{BASE_URL}/auth/logout",
            json=logout_all,
            headers=desktop_headers
        )
        if response.status_code == 200:
            logger.info("✅ Logged out from all devices")
            logger.info(response.json())
        
        logger.info("\n🎉 Authentication tests complete!")


if __name__ == "__main__":
    asyncio.run(test_auth_flow())
