"""
Test feedback system.
"""
import asyncio
import httpx
from loguru import logger
import uuid

BASE_URL = "http://localhost:8000"


async def test_feedback_flow():
    """Complete feedback flow test."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # 1. Register user
        logger.info("\n=== Registering User ===")
        register_data = {
            "email": "feedback_test@aikey.com",
            "password": "SecurePass123",
            "full_name": "Feedback Test User",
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
        
        # 2. Log multiple feedback events
        logger.info("\n=== Logging Feedback Events ===")
        
        feedback_events = [
            {
                "action": "accepted",
                "suggestion_text": "the quick brown fox",
                "source": "ngram",
                "latency": 5
            },
            {
                "action": "accepted",
                "suggestion_text": "jumps over the lazy",
                "source": "ngram",
                "latency": 4
            },
            {
                "action": "rejected",
                "suggestion_text": "completely wrong suggestion",
                "source": "llm",
                "latency": 1200
            },
            {
                "action": "accepted",
                "suggestion_text": "I am writing a report",
                "source": "llm",
                "latency": 1100
            },
            {
                "action": "ignored",
                "suggestion_text": "maybe later",
                "source": "hybrid",
                "latency": 800
            },
            {
                "action": "edited",
                "suggestion_text": "this is almost right",
                "source": "llm",
                "latency": 950,
                "user_edit": "this is exactly right"
            }
        ]
        
        for i, event in enumerate(feedback_events):
            feedback_request = {
                "device_id": "feedback_test_device",
                "suggestion_id": str(uuid.uuid4()),
                "action": event["action"],
                "suggestion_text": event["suggestion_text"],
                "suggestion_source": event["source"],
                "context_before": "The user was typing something here",
                "context_after": "",
                "user_edit": event.get("user_edit"),
                "latency_ms": event["latency"],
                "metadata": {"test": True}
            }
            
            response = await client.post(
                f"{BASE_URL}/feedback/log",
                json=feedback_request,
                headers=headers
            )
            
            if response.status_code == 200:
                logger.info(f"  ✅ Feedback {i+1}: {event['action']} - {event['suggestion_text'][:30]}")
            else:
                logger.error(f"  ❌ Feedback {i+1} failed: {response.text}")
        
        # Wait for background stats update
        await asyncio.sleep(1)
        
        # 3. Get statistics
        logger.info("\n=== Getting Feedback Statistics ===")
        response = await client.get(f"{BASE_URL}/feedback/stats", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Statistics retrieved")
            stats = response.json()
            logger.info(f"  Total suggestions: {stats['total_suggestions']}")
            logger.info(f"  Accepted: {stats['accepted_count']}")
            logger.info(f"  Rejected: {stats['rejected_count']}")
            logger.info(f"  Ignored: {stats['ignored_count']}")
            logger.info(f"  Edited: {stats['edited_count']}")
            logger.info(f"  Acceptance rate: {stats['acceptance_rate']:.1%}")
            logger.info(f"  Source preference: {stats['source_preference']}")
            logger.info(f"  Avg latency: {stats['avg_latency_ms']:.0f}ms")
        else:
            logger.error(f"❌ Stats failed: {response.text}")
        
        # 4. Get patterns
        logger.info("\n=== Getting Pattern Insights ===")
        response = await client.get(f"{BASE_URL}/feedback/patterns", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Patterns extracted")
            patterns = response.json()
            logger.info(f"  Common acceptances: {patterns['common_acceptances']}")
            logger.info(f"  Common rejections: {patterns['common_rejections']}")
            logger.info(f"  Preferred source: {patterns['preferred_source']}")
            logger.info(f"  Peak hours: {patterns['peak_performance_hours']}")
            logger.info(f"  Insights count: {patterns['insights_count']}")
        else:
            logger.error(f"❌ Patterns failed: {response.text}")
        
        # 5. Get feedback history
        logger.info("\n=== Getting Feedback History ===")
        response = await client.get(
            f"{BASE_URL}/feedback/history",
            params={"limit": 10},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ History retrieved")
            history = response.json()
            logger.info(f"  Total events: {history['count']}")
            for event in history['events'][:3]:
                logger.info(f"    - {event['action']}: {event['suggestion_text'][:30]}")
        
        # 6. Trigger learning
        logger.info("\n=== Triggering Learning Process ===")
        response = await client.post(f"{BASE_URL}/feedback/learn", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Learning process started")
            result = response.json()
            logger.info(f"  {result['message']}")
        
        # Wait for learning to complete
        await asyncio.sleep(2)
        
        # 7. Filter by action
        logger.info("\n=== Getting Accepted Suggestions Only ===")
        response = await client.get(
            f"{BASE_URL}/feedback/history",
            params={"action": "accepted", "limit": 10},
            headers=headers
        )
        if response.status_code == 200:
            history = response.json()
            logger.info(f"✅ Found {history['count']} accepted suggestions")
        
        logger.info("\n🎉 Feedback tests complete!")


if __name__ == "__main__":
    asyncio.run(test_feedback_flow())
