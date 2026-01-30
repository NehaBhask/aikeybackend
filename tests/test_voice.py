"""
Test voice transcription.
"""
import asyncio
import httpx
from loguru import logger
from pathlib import Path

BASE_URL = "http://localhost:8000"


async def test_voice_flow():
    """Complete voice flow test."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        
        # 1. Register user
        logger.info("\n=== Registering User ===")
        register_data = {
            "email": "voice_test@aikey.com",
            "password": "SecurePass123",
            "full_name": "Voice Test User",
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
        
        # 2. Check voice health
        logger.info("\n=== Checking Voice Health ===")
        response = await client.get(f"{BASE_URL}/voice/health", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Voice health check")
            health = response.json()
            logger.info(f"Whisper configured: {health['whisper_configured']}")
            logger.info(f"Temp dir: {health['temp_dir']}")
        
        # 3. Get stats
        logger.info("\n=== Getting Voice Stats ===")
        response = await client.get(f"{BASE_URL}/voice/stats", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Stats retrieved")
            stats = response.json()
            logger.info(f"Supported formats: {stats['supported_formats']}")
            logger.info(f"Max file size: {stats['max_file_size_mb']}MB")
            logger.info(f"Cache stats: {stats['cache_stats']}")
        
        # Note: Actual transcription test requires:
        # 1. OpenAI API key configured
        # 2. Audio file to upload
        
        logger.info("\n📝 To test transcription:")
        logger.info("1. Set OPENAI_API_KEY in .env")
        logger.info("2. Upload audio file:")
        logger.info("   curl -X POST http://localhost:8000/voice/transcribe \\")
        logger.info("     -H 'Authorization: Bearer <token>' \\")
        logger.info("     -F 'audio=@your_audio.wav'")
        
        logger.info("\n🎉 Voice tests complete!")


if __name__ == "__main__":
    asyncio.run(test_voice_flow())
