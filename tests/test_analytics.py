"""
Test analytics system.
"""
import asyncio
import httpx
from loguru import logger

BASE_URL = "http://localhost:8000"


async def test_analytics_flow():
    """Complete analytics flow test."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # 1. Register user
        logger.info("\n=== Registering User ===")
        register_data = {
            "email": "analytics_test@aikey.com",
            "password": "SecurePass123",
            "full_name": "Analytics Test User",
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
        
        # 2. Make some requests to generate metrics
        logger.info("\n=== Generating Traffic ===")
        
        # Various endpoints to test
        test_requests = [
            ("GET", "/auth/me"),
            ("GET", "/stm/status", {"device_id": "test"}),
            ("GET", "/ngram/stats"),
            ("GET", "/feedback/stats"),
        ]
        
        for method, endpoint, *params in test_requests:
            query = params[0] if params else {}
            
            if method == "GET":
                response = await client.get(
                    f"{BASE_URL}{endpoint}",
                    params=query,
                    headers=headers
                )
            
            logger.info(f"  Request: {method} {endpoint} → {response.status_code}")
        
        # Wait for metrics to be recorded
        await asyncio.sleep(1)
        
        # 3. Get system overview
        logger.info("\n=== System Overview ===")
        response = await client.get(
            f"{BASE_URL}/analytics/overview",
            params={"hours": 1},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Overview retrieved")
            overview = response.json()
            logger.info(f"Total requests (1h): {overview['total_requests_24h']}")
            logger.info(f"Avg latency: {overview['avg_latency_ms']:.2f}ms")
            logger.info(f"Error rate: {overview['error_rate']:.2%}")
            logger.info(f"Top endpoints: {len(overview['top_endpoints'])}")
        
        # 4. Get top endpoints
        logger.info("\n=== Top Endpoints ===")
        response = await client.get(
            f"{BASE_URL}/analytics/top-endpoints",
            params={"hours": 1, "limit": 5},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Top endpoints retrieved")
            top = response.json()
            for ep in top:
                logger.info(
                    f"  {ep['endpoint']}: {ep['count']} requests, "
                    f"{ep['avg_latency_ms']:.0f}ms avg"
                )
        
        # 5. Get user activity
        logger.info("\n=== User Activity ===")
        response = await client.get(
            f"{BASE_URL}/analytics/user-activity",
            params={"hours": 1},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Activity retrieved")
            activity = response.json()
            logger.info(f"Total requests: {activity['total_requests']}")
            logger.info(f"Endpoints used: {len(activity['endpoints_used'])}")
            logger.info(f"Avg latency: {activity['avg_latency_ms']:.2f}ms")
        
        # 6. Get hourly breakdown
        logger.info("\n=== Hourly Breakdown ===")
        response = await client.get(
            f"{BASE_URL}/analytics/hourly",
            params={"hours":6},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Hourly breakdown retrieved")
            breakdown = response.json()
            logger.info(f"Hours with activity: {len(breakdown)}")
            for hour_data in breakdown[:3]:
                logger.info(f"  {hour_data['hour']}: {hour_data['count']} requests")
        
        # 7. Get recent events
        logger.info("\n=== Recent Events ===")
        response = await client.get(
            f"{BASE_URL}/analytics/events",
            params={"hours": 1, "limit": 10},
            headers=headers
        )
        if response.status_code == 200:
            logger.info("✅ Events retrieved")
            events = response.json()
            logger.info(f"Total events: {len(events)}")
            for event in events[:3]:
                logger.info(
                    f"  {event['method']} {event['endpoint']}: "
                    f"{event['status_code']} in {event['latency_ms']}ms"
                )
        
        # 8. Check health
        logger.info("\n=== Analytics Health ===")
        response = await client.get(f"{BASE_URL}/analytics/health", headers=headers)
        if response.status_code == 200:
            logger.info("✅ Analytics healthy")
        
        logger.info("\n🎉 Analytics tests complete!")


if __name__ == "__main__":
    asyncio.run(test_analytics_flow())
