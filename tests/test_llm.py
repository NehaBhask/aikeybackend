"""
Test LLM functionality.
"""
import asyncio
import httpx
from loguru import logger

BASE_URL = "http://localhost:8000"


async def test_llm_flow():
    """Complete LLM flow test."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # 1. Register user
        logger.info("\n=== Registering User ===")
        register_data = {
            "email": "llm_test@aikey.com",
            "password": "SecurePass123",
            "full_name": "LLM Test User",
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
        
        # 2. Check LLM health
        logger.info("\n=== Checking LLM Health ===")
        response = await client.get(f"{BASE_URL}/suggestions/health", headers=headers)
        if response.status_code == 200:
            logger.info("✅ LLM health check")
            health = response.json()
            logger.info(f"OpenRouter: enabled={health['openrouter']['enabled']}, available={health['openrouter']['available']}")
            logger.info(f"Ollama: enabled={health['ollama']['enabled']}, available={health['ollama']['available']}")
        else:
            logger.error(f"❌ Health check failed: {response.text}")
        
        # 3. Update STM (for context)
        logger.info("\n=== Updating STM with Context ===")
        stm_update = {
            "device_id": "desktop_test",
            "text_window": {
                "before_cursor": "I am writing an email to my colleague about the upcoming project meeting. We need to discuss ",
                "cursor_position": 92
            },
            "current_context": {
                "app_name": "Gmail",
                "document_type": "email"
            },
            "mood_estimation": {
                "current_mood": "focused",
                "confidence": 0.8
            },
            "partial": True
        }
        
        response = await client.post(
            f"{BASE_URL}/stm/update",
            json=stm_update,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ STM updated with context")
        
        # 4. Generate suggestions WITH STM
        logger.info("\n=== Testing Suggestions WITH STM Context ===")
        suggestion_request = {
            "text_before": "I am writing an email to my colleague about the upcoming project meeting. We need to discuss ",
            "text_after": "",
            "max_suggestions": 3,
            "use_stm": True,
            "device_id": "desktop_test"
        }
        
        response = await client.post(
            f"{BASE_URL}/suggestions/generate",
            json=suggestion_request,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Suggestions generated (with STM)")
            result = response.json()
            logger.info(f"Source: {result['source']}")
            logger.info(f"Latency: {result['latency_ms']}ms")
            logger.info("Suggestions:")
            for i, sug in enumerate(result['suggestions'], 1):
                logger.info(f"  {i}. '{sug['text']}' (confidence: {sug['confidence']})")
        else:
            logger.error(f"❌ Suggestions failed: {response.text}")
        
        # 5. Generate suggestions WITHOUT STM
        logger.info("\n=== Testing Suggestions WITHOUT STM Context ===")
        suggestion_request["use_stm"] = False
        
        response = await client.post(
            f"{BASE_URL}/suggestions/generate",
            json=suggestion_request,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Suggestions generated (no STM)")
            result = response.json()
            logger.info(f"Source: {result['source']}")
            logger.info(f"Latency: {result['latency_ms']}ms")
            logger.info("Suggestions:")
            for i, sug in enumerate(result['suggestions'], 1):
                logger.info(f"  {i}. '{sug['text']}' (confidence: {sug['confidence']})")
        
        # 6. Test different context
        logger.info("\n=== Testing Code Context ===")
        code_request = {
            "text_before": "def calculate_fibonacci(n):\n    if n <= 1:\n        return n\n    return ",
            "text_after": "",
            "max_suggestions": 3,
            "use_stm": False
        }
        
        response = await client.post(
            f"{BASE_URL}/suggestions/generate",
            json=code_request,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Code suggestions generated")
            result = response.json()
            logger.info("Suggestions:")
            for i, sug in enumerate(result['suggestions'], 1):
                logger.info(f"  {i}. '{sug['text']}'")
        
        # 7. Test streaming completion
        logger.info("\n=== Testing Streaming Completion ===")
        completion_request = {
            "prompt": "Write a haiku about programming:",
            "max_tokens": 50,
            "temperature": 0.8,
            "stream": False  # Use non-streaming for easier testing
        }
        
        response = await client.post(
            f"{BASE_URL}/suggestions/complete",
            json=completion_request,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Completion generated")
            result = response.json()
            logger.info(f"Result:\n{result['completion']}")
        else:
            logger.error(f"❌ Completion failed: {response.text}")
        
        logger.info("\n🎉 LLM tests complete!")


if __name__ == "__main__":
    asyncio.run(test_llm_flow())
