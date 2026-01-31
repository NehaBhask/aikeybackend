"""Test MongoDB connection"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from config import get_settings

async def test_connection():
    settings = get_settings()
    print(f"Testing connection to: {settings.MONGODB_URL[:30]}...")
    
    try:
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000
        )
        await client.admin.command('ping')
        print("✓ Successfully connected to MongoDB!")
        print(f"  Database: {settings.MONGODB_DB_NAME}")
        client.close()
    except Exception as e:
        print(f"✗ Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_connection())
