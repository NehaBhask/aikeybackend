"""
Test intelligence modules.
"""
import asyncio
import httpx
from loguru import logger
from datetime import datetime

BASE_URL = "http://localhost:8000"


async def test_intelligence_flow():
    """Complete intelligence flow test."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # 1. Register user
        logger.info("\n=== Registering User ===")
        register_data = {
            "email": "intel_test@aikey.com",
            "password": "SecurePass123",
            "full_name": "Intelligence Test User",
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
        
        # 2. Create STM with behavioral signals
        logger.info("\n=== Creating STM with Behavioral Data ===")
        stm_update = {
            "device_id": "intel_test_device",
            "text_window": {
                "before_cursor": "I am writing a report about artificial intelligence and machine learning",
                "cursor_position": 70
            },
            "current_context": {
                "app_name": "Microsoft Word",
                "document_type": "document"
            },
            "behavioral_signals": {
                "typing_speed_wpm": 65.0,  # Fast typing
                "backspace_ratio": 0.08,   # Low errors
                "pause_duration_ms": 600   # Short pauses
            },
            "cross_app_context": {
                "recent_apps": ["chrome", "word", "notepad"],
                "clipboard_history": [
                    {
                        "content": "Machine learning is a subset of artificial intelligence",
                        "copied_at": datetime.utcnow().isoformat(),
                        "source_app": "Chrome"
                    },
                    {
                        "content": "Neural networks are inspired by biological neurons",
                        "copied_at": datetime.utcnow().isoformat(),
                        "source_app": "Chrome"
                    }
                ]
            },
            "partial": True
        }
        
        response = await client.post(
            f"{BASE_URL}/stm/update",
            json=stm_update,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ STM created with behavioral data")
        else:
            logger.error(f"❌ STM update failed: {response.text}")
            return
        
        # 3. Test full intelligence analysis
        logger.info("\n=== Testing Intelligence Analysis ===")
        analyze_request = {
            "device_id": "intel_test_device",
            "current_text": "artificial intelligence and machine learning applications"
        }
        
        response = await client.post(
            f"{BASE_URL}/intelligence/analyze",
            json=analyze_request,
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Intelligence analysis complete")
            result = response.json()
            
            # Mood
            if result.get("mood"):
                logger.info(f"\n📊 Mood Analysis:")
                logger.info(f"  Current mood: {result['mood']['current_mood']}")
                logger.info(f"  Confidence: {result['mood']['confidence']:.2f}")
                logger.info(f"  Factors:")
                for factor, score in result['mood']['factors'].items():
                    logger.info(f"    - {factor}: {score:.2f}")
            
            # Clipboard
            if result.get("clipboard_relevance"):
                logger.info(f"\n📋 Clipboard Relevance:")
                for item in result['clipboard_relevance']:
                    logger.info(f"  - Score: {item['relevance_score']:.2f}")
                    logger.info(f"    Content: {item['content'][:60]}...")
                    logger.info(f"    Source: {item.get('source_app', 'Unknown')}")
            
            # Workflow
            if result.get("workflow"):
                logger.info(f"\n🔄 Workflow Detection:")
                logger.info(f"  Type: {result['workflow']['type']}")
                logger.info(f"  Confidence: {result['workflow']['confidence']:.2f}")
                logger.info(f"  Context hints: {result['workflow']['context_hints']}")
            
            logger.info(f"\n⏱️  Analysis time: {result['analysis_time_ms']}ms")
        else:
            logger.error(f"❌ Analysis failed: {response.text}")
        
        # 4. Test mood endpoint only
        logger.info("\n=== Testing Mood Endpoint ===")
        response = await client.get(
            f"{BASE_URL}/intelligence/mood",
            params={"device_id": "intel_test_device"},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Mood retrieved")
            mood = response.json()
            logger.info(f"Mood: {mood['current_mood']} (confidence: {mood['confidence']:.2f})")
        
        # 5. Test with different behavioral patterns (stressed)
        logger.info("\n=== Testing Stressed Pattern ===")
        stressed_update = {
            "device_id": "intel_test_device",
            "behavioral_signals": {
                "typing_speed_wpm": 75.0,   # Very fast
                "backspace_ratio": 0.35,    # High errors
                "pause_duration_ms": 300    # Very short pauses
            },
            "partial": True
        }
        
        await client.post(f"{BASE_URL}/stm/update", json=stressed_update, headers=headers)
        
        response = await client.get(
            f"{BASE_URL}/intelligence/mood",
            params={"device_id": "intel_test_device"},
            headers=headers
        )
        if response.status_code == 200:
            mood = response.json()
            logger.info(f"✅ Stressed pattern detected: {mood['current_mood']}")
        
        # 6. Test clipboard relevance
        logger.info("\n=== Testing Clipboard Relevance ===")
        response = await client.get(
            f"{BASE_URL}/intelligence/clipboard",
            params={
                "device_id": "intel_test_device",
                "current_text": "machine learning neural networks"
            },
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Clipboard ranked")
            items = response.json()
            for i, item in enumerate(items, 1):
                logger.info(f"  {i}. Score: {item['relevance_score']:.2f} - {item['content'][:50]}...")
        
        # 7. Test workflow detection
        logger.info("\n=== Testing Workflow Detection ===")
        response = await client.get(
            f"{BASE_URL}/intelligence/workflow",
            params={"device_id": "intel_test_device"},
            headers=headers
        )
        if response.status_code == 200:
            workflow = response.json()
            if workflow:
                logger.info(f"✅ Workflow detected: {workflow['type']}")
                logger.info(f"   Confidence: {workflow['confidence']:.2f}")
            else:
                logger.info("No workflow detected")
        
        logger.info("\n🎉 Intelligence tests complete!")


if __name__ == "__main__":
    asyncio.run(test_intelligence_flow())
