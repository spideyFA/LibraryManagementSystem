"""
core/database.py
================
MongoDB connection management using Motor (async driver).
Demonstrates the Singleton pattern — one DB client for the entire app.
"""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from .config import settings


class Database:
    """
    Singleton database manager.

    OOP Concepts:
    - Encapsulation: _client and _db are private attributes
    - Class-level state: client/db shared across the app
    """
    _client: AsyncIOMotorClient = None
    _db: AsyncIOMotorDatabase = None

    @classmethod
    async def connect(cls) -> None:
        """Establish connection to MongoDB Atlas."""
        print(f"[DB] Connecting to MongoDB: {settings.MONGODB_URI[:30]}...")
        cls._client = AsyncIOMotorClient(settings.MONGODB_URI)
        cls._db = cls._client[settings.DB_NAME]
        print(f"[DB] Connected to database: '{settings.DB_NAME}'")

    @classmethod
    async def disconnect(cls) -> None:
        """Close the MongoDB connection gracefully."""
        if cls._client:
            cls._client.close()
            print("[DB] Disconnected from MongoDB.")

    @classmethod
    def get_db(cls) -> AsyncIOMotorDatabase:
        """Return the active database instance."""
        if cls._db is None:
            raise RuntimeError("Database not connected. Call Database.connect() first.")
        return cls._db

    @classmethod
    def get_collection(cls, name: str):
        """Get a named collection from the database."""
        return cls.get_db()[name]


# Convenience dependency for FastAPI routes
async def get_database() -> AsyncIOMotorDatabase:
    return Database.get_db()
