"""
Initialize MongoDB database with indexes.
Run this once after setting up MongoDB Atlas.
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from config import get_settings
from loguru import logger

settings = get_settings()


async def init_database():
    """Create indexes for MongoDB collections."""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]
    
    logger.info(f"Initializing database: {settings.MONGODB_DB_NAME}")
    
    # === USERS COLLECTION ===
    users_collection = db.users
    
    # Unique index on email
    await users_collection.create_index("email", unique=True)
    logger.info("✅ Created index: users.email (unique)")
    
    # Index on created_at for sorting
    await users_collection.create_index("created_at")
    logger.info("✅ Created index: users.created_at")
    
    # === SESSIONS COLLECTION ===
    sessions_collection = db.sessions
    
    # Compound index: user_id + is_active
    await sessions_collection.create_index([("user_id", 1), ("is_active", 1)])
    logger.info("✅ Created index: sessions.user_id + is_active")
    
    # Index on access_token_jti for fast lookup
    await sessions_collection.create_index("access_token_jti")
    logger.info("✅ Created index: sessions.access_token_jti")
    
    # Index on refresh_token_jti
    await sessions_collection.create_index("refresh_token_jti")
    logger.info("✅ Created index: sessions.refresh_token_jti")
    
    # Index on device_id
    await sessions_collection.create_index("device_id")
    logger.info("✅ Created index: sessions.device_id")
    
    # TTL index: auto-delete expired sessions
    await sessions_collection.create_index("expires_at", expireAfterSeconds=0)
    logger.info("✅ Created TTL index: sessions.expires_at")
    
    logger.info("🎉 Database initialization complete!")
    
    client.close()


if __name__ == "__main__":
    asyncio.run(init_database())
