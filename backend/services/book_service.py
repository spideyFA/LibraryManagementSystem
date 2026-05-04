"""
services/book_service.py
========================
Service layer for book CRUD operations.

OOP Concepts:
- ENCAPSULATION: DB operations hidden behind service methods
- CLASS METHODS: Service operations as class-level methods
- ABSTRACTION: Routes don't know about MongoDB — just call service methods
"""

from typing import Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from models.book import Book, BookCreateSchema, BookUpdateSchema
from utils.helpers import MongoHelper, DateTimeHelper


class BookService:
    """
    Service class for all book-related database operations.

    This class ENCAPSULATES all MongoDB interactions for books.
    Routes call these methods without knowing the DB internals.

    All methods are async (non-blocking) to support FastAPI's async framework.
    """

    COLLECTION = "books"

    def __init__(self, db: AsyncIOMotorDatabase):
        """Inject the database dependency (Dependency Injection pattern)."""
        self._db = db
        self._collection = db[self.COLLECTION]

    # ── CREATE ───────────────────────────────────────────────────────────────

    async def create_book(self, schema: BookCreateSchema) -> dict:
        """
        Create a new book record in MongoDB.
        Converts the Pydantic schema → Book object → dict for storage.
        """
        # Instantiate our OOP Book class (demonstrates Classes & Objects)
        book = Book(
            title=schema.title,
            author=schema.author,
            year_published=schema.year_published,
            isbn=schema.isbn,
            genre=schema.genre,
            total_copies=schema.total_copies,
            available_copies=schema.total_copies,  # All copies available at creation
        )

        # Check for duplicate ISBN
        existing = await self._collection.find_one({"isbn": schema.isbn})
        if existing:
            raise ValueError(f"A book with ISBN '{schema.isbn}' already exists.")

        doc = book.to_dict()
        result = await self._collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return MongoHelper.serialize_doc(doc)

    # ── READ ─────────────────────────────────────────────────────────────────

    async def get_all_books(self, skip: int = 0, limit: int = 20) -> list[dict]:
        """Fetch all books with optional pagination."""
        cursor = self._collection.find({}).skip(skip).limit(limit)
        docs = await cursor.to_list(length=limit)
        return MongoHelper.serialize_docs(docs)

    async def get_book_by_id(self, book_id: str) -> Optional[dict]:
        """Fetch a single book by its MongoDB ObjectId."""
        if not MongoHelper.is_valid_object_id(book_id):
            return None
        doc = await self._collection.find_one({"_id": ObjectId(book_id)})
        return MongoHelper.serialize_doc(doc) if doc else None

    async def search_books(self, query: str) -> list[dict]:
        """Search books by title or author using a text search."""
        regex = {"$regex": query, "$options": "i"}  # Case-insensitive
        cursor = self._collection.find({
            "$or": [
                {"title": regex},
                {"author": regex},
                {"genre": regex},
                {"isbn": regex},
            ]
        })
        docs = await cursor.to_list(length=50)
        return MongoHelper.serialize_docs(docs)

    async def count_books(self) -> int:
        """Return total number of books in the collection."""
        return await self._collection.count_documents({})

    # ── UPDATE ───────────────────────────────────────────────────────────────

    async def update_book(self, book_id: str, schema: BookUpdateSchema) -> Optional[dict]:
        """Update book fields. Only updates fields that are provided."""
        if not MongoHelper.is_valid_object_id(book_id):
            return None

        updates = schema.model_dump(exclude_none=True)
        if not updates:
            return await self.get_book_by_id(book_id)

        # If total_copies is updated, adjust available_copies proportionally
        if "total_copies" in updates:
            current = await self._collection.find_one({"_id": ObjectId(book_id)})
            if current:
                borrowed = current["total_copies"] - current["available_copies"]
                updates["available_copies"] = max(0, updates["total_copies"] - borrowed)

        await self._collection.update_one(
            {"_id": ObjectId(book_id)},
            {"$set": updates}
        )
        return await self.get_book_by_id(book_id)

    # ── DELETE ───────────────────────────────────────────────────────────────

    async def delete_book(self, book_id: str) -> bool:
        """Delete a book by ID. Returns True if deleted."""
        if not MongoHelper.is_valid_object_id(book_id):
            return False
        result = await self._collection.delete_one({"_id": ObjectId(book_id)})
        return result.deleted_count > 0

    # ── INVENTORY OPERATIONS ─────────────────────────────────────────────────

    async def checkout_copy(self, book_id: str) -> bool:
        """
        Decrement available_copies by 1 (atomic MongoDB operation).
        Returns True if a copy was successfully checked out.
        """
        result = await self._collection.update_one(
            {"_id": ObjectId(book_id), "available_copies": {"$gt": 0}},
            {"$inc": {"available_copies": -1}}
        )
        return result.modified_count > 0

    async def checkin_copy(self, book_id: str) -> bool:
        """
        Increment available_copies by 1 when a book is returned.
        Ensures we don't exceed total_copies.
        """
        book = await self._collection.find_one({"_id": ObjectId(book_id)})
        if not book:
            return False
        if book["available_copies"] >= book["total_copies"]:
            return False  # Already at max

        result = await self._collection.update_one(
            {"_id": ObjectId(book_id)},
            {"$inc": {"available_copies": 1}}
        )
        return result.modified_count > 0

    async def get_available_books(self) -> list[dict]:
        """Return only books with at least one available copy."""
        cursor = self._collection.find({"available_copies": {"$gt": 0}})
        docs = await cursor.to_list(length=100)
        return MongoHelper.serialize_docs(docs)

    # ── OOP DEMONSTRATION: Using our Book class for logic ────────────────────

    @staticmethod
    def calculate_fine_for_doc(book_doc: dict, days_overdue: int) -> float:
        """
        STATIC METHOD: Uses the Book OOP class to calculate a fine.
        This demonstrates that our OOP model classes are used for business logic,
        not just data storage.
        """
        item_type = book_doc.get("item_type", "Book")
        if item_type == "Book":
            book = Book(
                title=book_doc["title"],
                author=book_doc["author"],
                year_published=book_doc["year_published"],
                isbn=book_doc.get("isbn", ""),
            )
        else:
            from models.book import Magazine
            book = Magazine(
                title=book_doc["title"],
                author=book_doc["author"],
                year_published=book_doc["year_published"],
                issue_number=book_doc.get("issue_number", 1),
            )

        # POLYMORPHISM in action: same method, different result based on type
        return book.calculate_fine(days_overdue)
