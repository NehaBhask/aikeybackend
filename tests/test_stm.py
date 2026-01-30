"""
Test STM functionality.
"""
import asyncio
import httpx
from loguru import logger

BASE_URL = "http://localhost:8000"


async def test_stm_flow():
    """Complete STM flow test."""
    async with httpx.AsyncClient() as client:
        
        # 1. Register user
        logger.info("\n=== Registering User ===")
        register_data = {
            "email": "stm_test@aikey.com",
            "password": "SecurePass123",
            "full_name": "STM Test User",
            "device_name": "Desktop App",
            "device_platform": "desktop",
            "accept_terms": True,
            "accept_privacy": True
        }
        
        response = await client.post(f"{BASE_URL}/auth/register", json=register_data)
        if response.status_code == 201:
            logger.info("✅ User registered")
            auth_data = response.json()
            token = auth_data["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
        else:
            logger.error(f"❌ Registration failed: {response.text}")
            return
        
        # 2. Update STM
        logger.info("\n=== Testing STM Update ===")
        stm_update = {
            "device_id": "desktop_123",
            "text_window": {
                "before_cursor": "Hello, this is a test document. I am writing about ",
                "after_cursor": " and how it relates to AI technology.",
                "cursor_position": 55
            },
            "current_context": {
                "app_name": "Microsoft Word",
                "app_title": "Document1.docx",
                "document_type": "document"
            },
            "behavioral_signals": {
                "typing_speed_wpm": 45.5,
                "backspace_ratio": 0.12,
                "pause_duration_ms": 800
            },
            "partial": True
        }
        
        response = await client.post(
            f"{BASE_URL}/stm/update",
            json=stm_update,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ STM updated")
            stm_data = response.json()
            logger.info(f"STM size: {stm_data['size_bytes']} bytes")
        else:
            logger.error(f"❌ STM update failed: {response.text}")
            return
        
        # 3. Get STM
        logger.info("\n=== Testing STM Get ===")
        response = await client.get(
            f"{BASE_URL}/stm/get?device_id=desktop_123",
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ STM retrieved")
            stm = response.json()
            logger.info(f"Text before cursor: {stm['stm']['text_window']['before_cursor'][:50]}...")
            logger.info(f"Current app: {stm['stm']['current_context']['app_name']}")
        else:
            logger.error(f"❌ STM get failed: {response.text}")
        
        # 4. Get STM status
        logger.info("\n=== Testing STM Status ===")
        response = await client.get(f"{BASE_URL}/stm/status", headers=headers)
        if response.status_code == 200:
            logger.info("✅ STM status retrieved")
            status = response.json()
            logger.info(f"Total devices: {len(status['devices'])}")
            logger.info(f"Total size: {status['total_size_bytes']} bytes")
            logger.info(f"Max size: {status['max_size_bytes']} bytes")
        else:
            logger.error(f"❌ STM status failed: {response.text}")
        
        # 5. Update STM with partial merge
        logger.info("\n=== Testing Partial STM Update ===")
        partial_update = {
            "device_id": "desktop_123",
            "behavioral_signals": {
                "typing_speed_wpm": 50.0,
                "backspace_ratio": 0.08,
                "pause_duration_ms": 600
            },
            "partial": True
        }
        
        response = await client.post(
            f"{BASE_URL}/stm/update",
            json=partial_update,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ STM partially updated")
            stm = response.json()
            # Verify text_window is still there
            logger.info(f"Text still preserved: {stm['stm']['text_window']['before_cursor'][:30]}...")
        
        # 6. Add another device
        logger.info("\n=== Testing Multi-Device STM ===")
        mobile_update = {
            "device_id": "mobile_456",
            "text_window": {
                "before_cursor": "Mobile typing test",
                "cursor_position": 18
            },
            "current_context": {
                "app_name": "Gmail",
                "app_title": "Compose Email",
                "document_type": "email"
            },
            "partial": False
        }
        
        response = await client.post(
            f"{BASE_URL}/stm/update",
            json=mobile_update,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Mobile STM created")
        
        # Check status again
        response = await client.get(f"{BASE_URL}/stm/status", headers=headers)
        if response.status_code == 200:
            status = response.json()
            logger.info(f"Total devices now: {len(status['devices'])}")
            for device_id in status['devices']:
                logger.info(f"  - {device_id}")
        
        # 7. Clear specific device
        logger.info("\n=== Testing Clear Specific Device ===")
        response = await client.delete(
            f"{BASE_URL}/stm/clear?device_id=mobile_456",
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Mobile device cleared")
            result = response.json()
            logger.info(f"Devices cleared: {result['devices_cleared']}")
        
        # 8. Logout (should clear remaining STM)
        logger.info("\n=== Testing Logout with STM Cleanup ===")
        logout_data = {"all_devices": True}
        response = await client.post(
            f"{BASE_URL}/auth/logout",
            json=logout_data,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Logged out")
            result = response.json()
            logger.info(f"Sessions invalidated: {result['sessions_invalidated']}")
            logger.info(f"STM devices cleared: {result['stm_devices_cleared']}")
        
        # 9. Try to get STM after logout (should fail)
        logger.info("\n=== Verifying STM Cleared ===")
        response = await client.get(f"{BASE_URL}/stm/status", headers=headers)
        if response.status_code == 401:
            logger.info("✅ Token correctly invalidated")
        
        logger.info("\n🎉 STM tests complete!")


if __name__ == "__main__":
    asyncio.run(test_stm_flow())
