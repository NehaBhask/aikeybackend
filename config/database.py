"""
MongoDB Database Connection and Management.

This module handles MongoDB Atlas connectivity using Motor (async MongoDB driver).
It provides a singleton Database class for managing the connection lifecycle.

Why MongoDB Atlas:
    - Managed service: Auto-scaling, backups, monitoring included
    - Global distribution: Low-latency access from anywhere
    - Document model: Perfect for varied user data (different apps, contexts)

Why Motor:
    - Async/await support: Non-blocking I/O for FastAPI compatibility
    - Production-ready: Battle-tested in high-traffic environments
    - Connection pooling: Reuses connections for performance

Critical Windows SSL Issue:
    This module includes a workaround for SSL handshake failures on Windows.
    Root cause: Outdated OpenSSL version in Python on Windows
    Solution: Disable certificate verification (DEVELOPMENT ONLY!)
    
    For production: Upgrade Python/OpenSSL OR use proper certificates
    See: https://www.mongodb.com/community/forums/t/error-while-connecting-my-database-through-mongodb-compass/243317/9

Connection Strategy:
    - Lazy connection: Don't connect until first database operation
    - Non-blocking startup: App starts even if MongoDB is unreachable
    - Graceful degradation: Core features work without database
    
Database Schema (Collections):
    - users: User accounts and authentication
    - ltm_profiles: Long-term memory user profiles
    - ltm_patterns: Learned typing patterns
    - feedback_logs: User acceptance/rejection events
    - analytics_events: Performance and usage metrics

Design Decision:
    Why singleton pattern?
        - Single connection pool shared across all requests
        - Prevents connection leak from creating multiple clients
        - Easier to manage lifetime (startup → shutdown)
"""
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from config.settings import get_settings
from loguru import logger
from typing import Optional
import certifi  # Provides Mozilla's CA bundle for SSL
import ssl


settings = get_settings()


class Database:
    """
    MongoDB connection manager singleton.
    
    This class maintains a single AsyncIOMotorClient instance shared
    across the entire application. The connection is established lazily
    on first use and closed during app shutdown.
    
    Attributes:
        client: Motor async client instance (None if not connected)
    
    Usage:
        # During app startup (main.py lifespan):
        await Database.connect_db()
        
        # In FastAPI route:
        async def my_route(db = Depends(get_db)):
            users = await db.users.find_one({"email": "user@example.com"})
        
        # During app shutdown:
        await Database.close_db()
    
    Design Note:
        The client is stored as a class variable, not instance variable.
        This makes Database a true singleton without needing __new__ or metaclasses.
    """
    
    # Class-level variable = shared across all instances (singleton pattern)
    client: Optional[AsyncIOMotorClient] = None
    
    @classmethod
    async def connect_db(cls):
        """
        Establish connection to MongoDB Atlas.
        
        This method creates a Motor client with optimized settings:
            - Connection pool: Reuses connections for performance
            - Timeouts: Fails fast if MongoDB is unreachable
            - SSL/TLS: Encrypted connection (with Windows workaround)
        
        Raises:
            ConnectionFailure: MongoDB rejects connection attempt
            ServerSelectionTimeoutError: MongoDB unreachable (network issue)
        
        Note:
            This uses tlsAllowInvalidCertificates=True for Windows compatibility.
            This is INSECURE and should only be used in development.
            For production, upgrade Python/OpenSSL or use proper certificates.
        """
        try:
            logger.info("🔄 Connecting to MongoDB Atlas...")
            
            # ===== WINDOWS SSL FIX =====
            # Problem: Python on Windows has outdated OpenSSL that fails SSL handshake
            # Solution: Disable certificate verification (DEV ONLY!)
            # Proper fix: Upgrade Python to 3.11+ OR install newer OpenSSL
            # See: https://www.mongodb.com/community/forums/t/error-while-connecting-my-database-through-mongodb-compass/243317/9
            
            cls.client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                
                # Connection pool settings (Motor uses smaller pools than pymongo)
                maxPoolSize=settings.MONGODB_MAX_CONNECTIONS,  # Max concurrent operations
                minPoolSize=settings.MONGODB_MIN_CONNECTIONS,  # Keep-alive connections
                
                # Timeout: Fail fast if MongoDB is down (don't block app startup)
                serverSelectionTimeoutMS=10000,  # 10 seconds max wait
                
                # ===== SSL/TLS Configuration (Windows Fix) =====
                tls=True,  # Enable encrypted connection
                
                # WARNING: These settings disable certificate validation!
                # Only use in development. For production, fix your SSL setup.
                tlsAllowInvalidCertificates=True,   # Skip cert validation
                tlsAllowInvalidHostnames=True,      # Skip hostname check
            )
            
            # Test connection by sending a ping command
            # This ensures we're actually connected, not just holding a client object
            await cls.client.admin.command('ping')
            
            logger.success(f"✅ Connected to MongoDB: {settings.MONGODB_DB_NAME}")
            logger.warning("⚠️  Using tlsAllowInvalidCertificates=True (development only)")
            logger.warning("⚠️  For production, upgrade Python/OpenSSL or use proper certificates")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            # Don't crash the app - log warning and continue
            # Rationale: Core suggestion features use in-memory STM, not MongoDB
            logger.error(f"❌ MongoDB connection failed: {e}")
            logger.warning(f"⚠️  MongoDB connection failed (running without database)")
            logger.warning("Some features may not work without database connection")
            
            # Set client to None so get_database() knows we're offline
            cls.client = None
    
    @classmethod
    async def close_db(cls):
        """
        Close database connection and cleanup resources.
        
        This method is called during app shutdown to properly close
        all connections in the pool and free system resources.
        
        Design Note:
            Motor's client.close() is synchronous, but we make this async
            for consistency with connect_db() and to allow future async cleanup.
        """
        if cls.client:
            cls.client.close()  # Close all pooled connections
            logger.info("🔌 MongoDB connection closed")
    
    @classmethod
    def get_database(cls):
        """
        Get the database instance for running queries.
        
        Returns:
            AsyncIOMotorDatabase: MongoDB database object
            None: If connection was never established or failed
        
        Usage:
            db = Database.get_database()
            if db:
                await db.users.find_one({"email": "test@example.com"})
        
        Design Note:
            Returns None instead of raising exception to allow graceful degradation.
            Callers should check for None and handle database unavailability.
        """
        if cls.client is None:
            logger.warning("Database accessed before connection established")
            return None
        
        # Return database object (not collection)
        # Collections are accessed via db.collection_name
        return cls.client[settings.MONGODB_DB_NAME]


async def get_db():
    """
    FastAPI dependency for database access.
    
    This function is used as a dependency in route handlers:
        @router.get("/users")
        async def list_users(db = Depends(get_db)):
            return await db.users.find().to_list(100)
    
    Returns:
        AsyncIOMotorDatabase: Database instance
    
    Raises:
        RuntimeError: If database is not connected
    
    Design Note:
        FastAPI calls this function before each route handler that depends on it.
        The database instance is injected into the route automatically.
        
        Why raise RuntimeError:
            Routes that depend on database MUST have it available.
            If optional, use Database.get_database() directly instead.
    """
    db = Database.get_database()
    
    if db is None:
        # Database is required for this route - fail loudly
        raise RuntimeError("Database not connected. Call connect_db() first.")
    
    return db