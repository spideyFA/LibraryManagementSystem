"""
main.py
=======
FastAPI application entry point.

Run with: uvicorn main:app --reload --port 8000
API Docs: http://localhost:8000/docs
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from core.config import settings
from core.database import Database
from routes import books_router, members_router, loans_router


# ─────────────────────────────────────────────────────────────────────────────
# LIFESPAN: Connect/disconnect DB on startup/shutdown
# ─────────────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown events."""
    print("=" * 50)
    print(f"  Starting {settings.APP_TITLE} v{settings.APP_VERSION}")
    print("=" * 50)
    await Database.connect()
    yield
    await Database.disconnect()
    print("[App] Shutting down gracefully.")


# ─────────────────────────────────────────────────────────────────────────────
# APP INSTANCE
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description="""
## 📚 LibraryOS — OOP Library Management System

A FastAPI + MongoDB backend that demonstrates all major **OOP concepts**:

- **Abstraction**: `AbstractLibraryItem` defines a contract for all library items
- **Encapsulation**: Private attributes with `@property` accessors
- **Inheritance**: `Book` and `Magazine` extend `LibraryItem`; `PremiumMember` extends `Member`
- **Multiple Inheritance**: `PremiumMember(Member, DigitalAccessMixin)`
- **Polymorphism**: `calculate_fine()` behaves differently for Book ($0.50/day) vs Magazine ($0.20/day)
- **Static & Class Methods**: Factory methods, validators, utility functions
    """,
    lifespan=lifespan,
)

# ─────────────────────────────────────────────────────────────────────────────
# MIDDLEWARE
# ─────────────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # For development; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────────────────────────────────────
# ROUTERS
# ─────────────────────────────────────────────────────────────────────────────

app.include_router(books_router)
app.include_router(members_router)
app.include_router(loans_router)


# ─────────────────────────────────────────────────────────────────────────────
# ROOT ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_TITLE,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "status": "running",
        "oop_concepts": [
            "Abstraction (AbstractLibraryItem ABC)",
            "Encapsulation (private attrs + properties)",
            "Single Inheritance (Book, Magazine → LibraryItem)",
            "Multiple Inheritance (PremiumMember → Member + DigitalAccessMixin)",
            "Polymorphism (calculate_fine overridden per item type)",
            "Static & Class Methods (factories, validators)",
            "Magic Methods (__str__, __eq__, __lt__)",
        ]
    }


@app.get("/health", tags=["Root"])
async def health():
    return {"status": "ok", "database": settings.DB_NAME}
