"""
System health check and validation script.
"""
import asyncio
import httpx
from loguru import logger
from typing import Dict, List
import sys


class HealthChecker:
    """Comprehensive system health checker."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = []
    
    async def check_endpoint(self, name: str, endpoint: str, method: str = "GET") -> Dict:
        """Check a single endpoint."""
        url = f"{self.base_url}{endpoint}"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                if method == "GET":
                    response = await client.get(url)
                else:
                    response = await client.post(url, json={})
                
                success = response.status_code < 500
                
                return {
                    "name": name,
                    "endpoint": endpoint,
                    "status": "✅ PASS" if success else "❌ FAIL",
                    "status_code": response.status_code,
                    "healthy": success
                }
        
        except Exception as e:
            return {
                "name": name,
                "endpoint": endpoint,
                "status": "❌ FAIL",
                "error": str(e),
                "healthy": False
            }
    
    async def run_checks(self) -> bool:
        """Run all health checks."""
        
        logger.info("🔍 Starting System Health Checks...")
        logger.info("=" * 60)
        
        # Define checks
        checks = [
            ("Core Health", "/health"),
            ("API Docs", "/docs"),
            ("Analytics Health", "/analytics/health"),
        ]
        
        # Run checks
        tasks = [
            self.check_endpoint(name, endpoint)
            for name, endpoint in checks
        ]
        
        results = await asyncio.gather(*tasks)
        
        # Display results
        logger.info("\n📊 Health Check Results:")
        logger.info("-" * 60)
        
        all_healthy = True
        for result in results:
            status = result["status"]
            name = result["name"]
            endpoint = result["endpoint"]
            
            logger.info(f"{status} {name:30} {endpoint}")
            
            if not result["healthy"]:
                all_healthy = False
                if "error" in result:
                    logger.error(f"   Error: {result['error']}")
        
        logger.info("=" * 60)
        
        if all_healthy:
            logger.info("✅ All health checks PASSED!")
            return True
        else:
            logger.error("❌ Some health checks FAILED")
            return False
    
    async def check_dependencies(self) -> bool:
        """Check that all dependencies are importable."""
        
        logger.info("\n🔍 Checking Dependencies...")
        logger.info("-" * 60)
        
        dependencies = [
            "fastapi",
            "uvicorn",
            "motor",
            "pymongo",
            "jose",
            "passlib",
            "cryptography",
            "httpx",
            "loguru",
            "nltk",
            "openai",
            "magic",
        ]
        
        all_ok = True
        for dep in dependencies:
            try:
                __import__(dep)
                logger.info(f"✅ {dep:20} imported successfully")
            except ImportError as e:
                logger.error(f"❌ {dep:20} FAILED: {e}")
                all_ok = False
        
        logger.info("=" * 60)
        return all_ok
    
    def check_environment(self) -> bool:
        """Check environment configuration."""
        
        logger.info("\n🔍 Checking Environment...")
        logger.info("-" * 60)
        
        import os
        from dotenv import load_dotenv
        
        load_dotenv()
        
        required_vars = [
            "SECRET_KEY",
            "STM_ENCRYPTION_KEY",
            "MONGODB_URI",
        ]
        
        optional_vars = [
            "OPENROUTER_API_KEY",
            "OPENAI_API_KEY",
            "OLLAMA_BASE_URL",
        ]
        
        all_ok = True
        
        # Check required
        for var in required_vars:
            value = os.getenv(var)
            if value:
                logger.info(f"✅ {var:30} configured")
            else:
                logger.error(f"❌ {var:30} MISSING (required)")
                all_ok = False
        
        # Check optional
        for var in optional_vars:
            value = os.getenv(var)
            if value:
                logger.info(f"✅ {var:30} configured (optional)")
            else:
                logger.warning(f"⚠️  {var:30} not configured (optional)")
        
        logger.info("=" * 60)
        return all_ok


async def main():
    """Run all health checks."""
    
    logger.info("\n" + "=" * 60)
    logger.info("AI KEYBOARD BACKEND - SYSTEM HEALTH CHECK")
    logger.info("=" * 60 + "\n")
    
    checker = HealthChecker()
    
    # 1. Check dependencies
    deps_ok = await checker.check_dependencies()
    
    # 2. Check environment
    env_ok = checker.check_environment()
    
    # 3. Check endpoints (if server is running)
    endpoints_ok = await checker.run_checks()
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("SUMMARY")
    logger.info("=" * 60)
    
    logger.info(f"Dependencies: {'✅ PASS' if deps_ok else '❌ FAIL'}")
    logger.info(f"Environment:  {'✅ PASS' if env_ok else '❌ FAIL'}")
    logger.info(f"Endpoints:    {'✅ PASS' if endpoints_ok else '❌ FAIL'}")
    
    overall = deps_ok and env_ok and endpoints_ok
    
    logger.info("=" * 60)
    
    if overall:
        logger.info("\n🎉 System is HEALTHY and ready for deployment!")
        return 0
    else:
        logger.error("\n⚠️  System has issues. Please fix before deploying.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
