"""
Test N-gram functionality.
"""
import asyncio
import httpx
from loguru import logger

BASE_URL = "http://localhost:8000"


async def test_ngram_flow():
    """Complete N-gram flow test."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # 1. Register user
        logger.info("\n=== Registering User ===")
        register_data = {
            "email": "ngram_test@aikey.com",
            "password": "SecurePass123",
            "full_name": "N-gram Test User",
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
        
        # 2. Get N-gram stats
        logger.info("\n=== Checking N-gram Stats ===")
        response = await client.get(f"{BASE_URL}/ngram/stats", headers=headers)
        if response.status_code == 200:
            logger.info("✅ N-gram stats retrieved")
            stats = response.json()
            logger.info(f"N-gram size: {stats['n']}")
            logger.info(f"Total n-grams: {stats['total_ngrams']}")
            logger.info(f"Vocabulary size: {stats['vocab_size']}")
            logger.info(f"Latency target: {stats['latency_target_ms']}ms")
        else:
            logger.error(f"❌ Stats failed: {response.text}")
        
        # 3. Test N-gram suggestions
        logger.info("\n=== Testing N-gram Suggestions ===")
        response = await client.get(
            f"{BASE_URL}/ngram/suggest",
            params={
                "text_before": "I am going to the",
                "max_suggestions": 3
            },
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ N-gram suggestions generated")
            result = response.json()
            logger.info(f"Latency: {result['latency_ms']}ms")
            logger.info("Suggestions:")
            for sug in result['suggestions']:
                logger.info(f"  - '{sug['text']}' (confidence: {sug['confidence']:.2f})")
        else:
            logger.error(f"❌ N-gram suggestions failed: {response.text}")
        
        # 4. Train N-gram model
        logger.info("\n=== Training N-gram Model ===")
        train_text = """
        I am writing a comprehensive report about artificial intelligence.
        The report discusses machine learning algorithms and neural networks.
        I need to finish this report by tomorrow morning.
        Please let me know if you have any questions about the content.
        Thank you for your time and patience with this project.
        I will send you the final draft as soon as possible.
        """
        
        response = await client.post(
            f"{BASE_URL}/ngram/train",
            json={"text": train_text},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Training scheduled")
            result = response.json()
            logger.info(f"Text length: {result['text_length']} chars")
        else:
            logger.error(f"❌ Training failed: {response.text}")
        
        # Wait for background training
        await asyncio.sleep(1)
        
        # 5. Test suggestions after training
        logger.info("\n=== Testing After Training ===")
        response = await client.get(
            f"{BASE_URL}/ngram/suggest",
            params={
                "text_before": "I am writing a",
                "max_suggestions": 3
            },
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Suggestions after training")
            result = response.json()
            logger.info("Suggestions:")
            for sug in result['suggestions']:
                logger.info(f"  - '{sug['text']}' (confidence: {sug['confidence']:.2f})")
        
        # 6. Test HYBRID suggestions (N-gram + LLM)
        logger.info("\n=== Testing HYBRID Suggestions ===")
        response = await client.post(
            f"{BASE_URL}/ngram/hybrid",
            params={
                "text_before": "The quick brown fox jumps over the",
                "max_suggestions": 5,
                "use_stm": False,
                "wait_for_both": True  # Wait for both N-gram and LLM
            },
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Hybrid suggestions generated")
            result = response.json()
            logger.info(f"Total latency: {result['total_latency_ms']}ms")
            logger.info(f"N-gram latency: {result['ngram_latency_ms']}ms")
            logger.info(f"LLM latency: {result['llm_latency_ms']}ms")
            logger.info(f"First responder: {result['first_responder']}")
            logger.info(f"Sources used: {result['sources_used']}")
            logger.info("Suggestions:")
            for sug in result['suggestions']:
                logger.info(f"  - '{sug['text']}' from {sug['source']} (confidence: {sug['confidence']:.2f})")
        else:
            logger.error(f"❌ Hybrid suggestions failed: {response.text}")
        
        # 7. Test hybrid WITHOUT waiting for both (first responder)
        logger.info("\n=== Testing HYBRID (First Responder) ===")
        response = await client.post(
            f"{BASE_URL}/ngram/hybrid",
            params={
                "text_before": "I would like to thank you for",
                "max_suggestions": 3,
                "use_stm": False,
                "wait_for_both": False  # Return first available
            },
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Hybrid (first responder)")
            result = response.json()
            logger.info(f"Total latency: {result['total_latency_ms']}ms")
            logger.info(f"First responder: {result['first_responder']}")
            logger.info("Suggestions:")
            for sug in result['suggestions']:
                logger.info(f"  - '{sug['text']}' from {sug['source']}")
        
        # 8. Check stats again
        logger.info("\n=== Final Stats ===")
        response = await client.get(f"{BASE_URL}/ngram/stats", headers=headers)
        if response.status_code == 200:
            stats = response.json()
            logger.info(f"Total n-grams after training: {stats['total_ngrams']}")
            logger.info(f"Vocabulary size: {stats['vocab_size']}")
        
        logger.info("\n🎉 N-gram tests complete!")


if __name__ == "__main__":
    asyncio.run(test_ngram_flow())
