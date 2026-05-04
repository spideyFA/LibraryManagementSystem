"""
core/config.py
==============
Application settings loaded from environment variables.
Demonstrates use of Pydantic BaseSettings for configuration management.
"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """
    Application-wide settings.
    Values are read from environment variables or a .env file.
    """
    MONGODB_URI: str = Field(
        default="mongodb://localhost:27017",
        description="MongoDB connection URI"
    )
    DB_NAME: str = Field(
        default="library_db",
        description="MongoDB database name"
    )
    APP_TITLE: str = "LibraryOS API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Loan settings
    DEFAULT_LOAN_DAYS: int = 14          # Regular member loan period
    PREMIUM_LOAN_DAYS: int = 30          # Premium member loan period
    REGULAR_BORROW_LIMIT: int = 3        # Max books for regular member
    PREMIUM_BORROW_LIMIT: int = 10       # Max books for premium member

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Singleton instance used across the app
settings = Settings()
