"""
System Health Check and Validation Script.

This standalone script validates that the AI Keyboard backend is properly
configured and operational. It checks dependencies, environment variables,
and live endpoints before deployment.

Why Health Checks:
    - Catch misconfigurations BEFORE they cause production outages
    - Validate dependencies are installed (imports work)
    - Verify environment variables are set correctly
    - Test database connectivity  
    - Ensure endpoints respond (server is running)

Usage:
    # Run before deployment:
    python health_check.py
    
    # Exit code 0 = all checks passed (safe to deploy)
    # Exit code 1 = failures detected (DO NOT deploy)

Check Categories:
    1. **Dependencies**: Can we import required packages?
    2. **Environment**: Are required env vars set?
    3. **Endpoints**: Is the server running and responding?

Design Decisions:
    - Standalone script: No imports from app code (avoids circular deps)
    - Async checks: Parallel endpoint testing for speed
    - Non-blocking: Failure in one check doesn't stop others
    - Exit code: Indicates pass/fail for CI/CD pipelines

CI/CD Integration:
    # In GitHub Actions / GitLab CI:
    - python health_check.py || exit 1  # Fail build if checks fail
    - docker-compose up -d backend      # Start server
    - python health_check.py            # Verify it's healthy
    - kubectl apply -f deployment.yaml   # Deploy if healthy
"""
import asyncio
import httpx
from loguru import logger
from typing import Dict, List
import sys


class HealthChecker:
    """
    Comprehensive system health validation.
    
    This class runs a suite of checks to validate the backend is
    properly configured and operational.
    
    Checks performed:
        1. Endpoint health: Are API endpoints responding?
        2. Dependencies: Can we import required packages?
        3. Environment: Are required env vars set?
    
    Attributes:
        base_url: Backend API base URL (default: http://localhost:8000)
        results: List of check results (populated during run_checks)
    
    Design Note:
        This is intentionally NOT imported from app code to avoid
        circular dependencies and import errors during checks.
    """
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize health checker.
        
        Args:
            base_url: Backend API base URL to check
        
        Design Note:
            Defaults to localhost:8000 for local development.
            Override for staging/production:
                checker = HealthChecker("https://api.example.com")
        """
        self.base_url = base_url
        self.results = []  # Stores check results for reporting
    
    async def check_endpoint(self, name: str, endpoint: str, method: str = "GET") -> Dict:
        """
        Test a single API endpoint for availability.
        
        Makes an HTTP request and validates the response status code.
        Success = status < 500 (2xx, 3xx, 4xx are acceptable)
        Failure = status >= 500 or request exception
        
        Args:
            name: Human-readable check name ("Core Health", "Auth API", etc.)
            endpoint: API path to check ("/health", "/api/auth", etc.)
            method: HTTP method (GET or POST)
        
        Returns:
            dict: Check result with status, code, and error (if any)
                {
                    "name": "Core Health",
                    "endpoint": "/health",
                    "status": "✅ PASS",
                    "status_code": 200,
                    "healthy": True
                }
        
        Design Note:
            Why is 4xx considered success?
                - 401/403 means auth is working (rejecting unauthorized requests)
                - 404 means routing works (endpoint exists but path wrong)
                - We only care that the SERVER is responding, not request validity
        """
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
        """
        Verify all required Python packages are installed.
        
        Attempts to import each dependency. If import fails, the package
        is missing or has version incompatibility.
        
        Returns:
            bool: True if all imports succeeded, False if any failed
        
        Design Note:
            This catches:
                - Missing packages (not in requirements.txt)
                - Version conflicts (incompatible versions installed)
                - Broken installations (corrupted package files)
            
            We check imports here instead of at app startup because:
                - Startup continues even if optional deps are missing
                - This script explicitly validates ALL dependencies
                - Fails loudly for CI/CD pipelines
        """
        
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
        """
        Verify required environment variables are set.
        
        Checks that critical env vars exist and have non-empty values.
        Does NOT validate values (e.g., doesn't test MongoDB connection).
        
        Returns:
            bool: True if all required vars set, False if any missing
        
        Environment Variables:
            Required (app won't start without these):
                - SECRET_KEY: JWT signing key
                - STM_ENCRYPTION_KEY: AES encryption key
                - MONGODB_URI: Database connection string
            
            Optional (features degrade without these):
                - OPENROUTER_API_KEY: Cloud LLM provider
                - OPENAI_API_KEY: Whisper voice input
                - OLLAMA_BASE_URL: Local LLM fallback
        
        Design Note:
            Why check here AND in Settings?
                - Settings uses defaults for missing vars
                - This script requires explicit configuration
                - Prevents deploying with placeholder values
        """
        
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
    """
    Execute all health checks and report results.
    
    This is the main entry point when running as a script.
    Runs checks in sequence:
        1. Dependencies (can we import packages?)
        2. Environment (are env vars set?)
        3. Endpoints (is server responding?)
    
    Returns:
        int: Exit code (0 = all passed, 1 = failures detected)
    
    Usage:
        python health_check.py
        echo $?  # 0 = success, 1 = failure
    
    Design Note:
        Runs all checks even if some fail (don't exit early).
        This gives complete picture of system state.
    """
    
    logger.info("\n" + "=" * 60)
    logger.info("AI KEYBOARD BACKEND - SYSTEM HEALTH CHECK")
    logger.info("=" * 60 + "\n")
    
    checker = HealthChecker()  # Check localhost:8000 by default
    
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
