"""
models/book.py
==============
Book and Magazine classes demonstrating Inheritance and Polymorphism.

OOP Concepts:
- SINGLE INHERITANCE: Book(LibraryItem) and Magazine(LibraryItem)
- POLYMORPHISM: calculate_fine() and get_item_type() behave differently per class
- METHOD OVERRIDING: Each subclass overrides parent methods
- CLASS METHODS: from_dict() factory method
- PYDANTIC SCHEMAS: For FastAPI request/response validation
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator
from .base import LibraryItem


# ─────────────────────────────────────────────────────────────────────────────
# BOOK CLASS — Single Inheritance from LibraryItem
# ─────────────────────────────────────────────────────────────────────────────

class Book(LibraryItem):
    """
    Represents a physical book in the library.

    INHERITANCE: Inherits all attributes and methods from LibraryItem.
    POLYMORPHISM: Overrides calculate_fine() with book-specific rate ($0.50/day).
    """

    FINE_RATE_PER_DAY: float = 0.50   # Class constant: shared by all Book instances

    def __init__(
        self,
        title: str,
        author: str,
        year_published: int,
        isbn: str,
        genre: str = "General",
        available_copies: int = 1,
        total_copies: int = 1,
        item_id: Optional[str] = None,
    ):
        # Call parent __init__ via super() — fundamental to inheritance
        super().__init__(
            title=title,
            author=author,
            year_published=year_published,
            available_copies=available_copies,
            total_copies=total_copies,
            item_id=item_id,
        )
        self._isbn: str = isbn
        self._genre: str = genre

    # ── Properties ──────────────────────────────────────────────────────────

    @property
    def isbn(self) -> str:
        return self._isbn

    @property
    def genre(self) -> str:
        return self._genre

    @genre.setter
    def genre(self, value: str):
        self._genre = value.strip()

    # ── POLYMORPHISM: Overriding parent methods ──────────────────────────────

    def calculate_fine(self, days_overdue: int) -> float:
        """
        POLYMORPHISM: Book-specific fine calculation.
        Rate: $0.50 per day overdue. Max fine: $20.
        """
        if days_overdue <= 0:
            return 0.0
        fine = days_overdue * self.FINE_RATE_PER_DAY
        return min(fine, 20.0)  # Cap at $20

    def get_item_type(self) -> str:
        """POLYMORPHISM: Returns 'Book' for this class."""
        return "Book"

    def get_display_info(self) -> dict:
        """POLYMORPHISM: Extends parent display info with book-specific fields."""
        info = super().get_display_info()   # Reuse parent logic
        info.update({
            "isbn": self._isbn,
            "genre": self._genre,
            "fine_rate_per_day": self.FINE_RATE_PER_DAY,
        })
        return info

    # ── Class Method: Factory Pattern ────────────────────────────────────────

    @classmethod
    def from_dict(cls, data: dict) -> "Book":
        """
        CLASS METHOD: Factory method to create a Book from a dictionary.
        Useful when loading data from MongoDB.
        """
        return cls(
            title=data["title"],
            author=data["author"],
            year_published=data["year_published"],
            isbn=data.get("isbn", ""),
            genre=data.get("genre", "General"),
            available_copies=data.get("available_copies", 1),
            total_copies=data.get("total_copies", 1),
            item_id=str(data.get("_id", "")),
        )

    def to_dict(self) -> dict:
        """Serialize the Book to a MongoDB-compatible dict."""
        return {
            "title": self._title,
            "author": self._author,
            "year_published": self._year_published,
            "isbn": self._isbn,
            "genre": self._genre,
            "available_copies": self._available_copies,
            "total_copies": self._total_copies,
            "item_type": self.get_item_type(),
        }


# ─────────────────────────────────────────────────────────────────────────────
# MAGAZINE CLASS — Another Single Inheritance from LibraryItem
# ─────────────────────────────────────────────────────────────────────────────

class Magazine(LibraryItem):
    """
    Represents a magazine or periodical.

    POLYMORPHISM: calculate_fine() has a lower rate ($0.20/day) vs Book ($0.50/day).
    Both Book and Magazine respond to the SAME interface but with DIFFERENT behavior.
    """

    FINE_RATE_PER_DAY: float = 0.20   # Magazines are cheaper to fine

    def __init__(
        self,
        title: str,
        author: str,
        year_published: int,
        issue_number: int,
        category: str = "General",
        available_copies: int = 1,
        total_copies: int = 1,
        item_id: Optional[str] = None,
    ):
        super().__init__(
            title=title,
            author=author,
            year_published=year_published,
            available_copies=available_copies,
            total_copies=total_copies,
            item_id=item_id,
        )
        self._issue_number: int = issue_number
        self._category: str = category

    @property
    def issue_number(self) -> int:
        return self._issue_number

    @property
    def category(self) -> str:
        return self._category

    # ── POLYMORPHISM ─────────────────────────────────────────────────────────

    def calculate_fine(self, days_overdue: int) -> float:
        """
        POLYMORPHISM: Magazine fine is lower than Book fine.
        Rate: $0.20 per day. Max fine: $5.
        """
        if days_overdue <= 0:
            return 0.0
        fine = days_overdue * self.FINE_RATE_PER_DAY
        return min(fine, 5.0)

    def get_item_type(self) -> str:
        """POLYMORPHISM: Returns 'Magazine' for this class."""
        return "Magazine"

    def get_display_info(self) -> dict:
        info = super().get_display_info()
        info.update({
            "issue_number": self._issue_number,
            "category": self._category,
            "fine_rate_per_day": self.FINE_RATE_PER_DAY,
        })
        return info

    @classmethod
    def from_dict(cls, data: dict) -> "Magazine":
        return cls(
            title=data["title"],
            author=data.get("author", "Various"),
            year_published=data["year_published"],
            issue_number=data.get("issue_number", 1),
            category=data.get("category", "General"),
            available_copies=data.get("available_copies", 1),
            total_copies=data.get("total_copies", 1),
            item_id=str(data.get("_id", "")),
        )

    def to_dict(self) -> dict:
        return {
            "title": self._title,
            "author": self._author,
            "year_published": self._year_published,
            "issue_number": self._issue_number,
            "category": self._category,
            "available_copies": self._available_copies,
            "total_copies": self._total_copies,
            "item_type": self.get_item_type(),
        }


# ─────────────────────────────────────────────────────────────────────────────
# PYDANTIC SCHEMAS — for FastAPI request/response validation
# ─────────────────────────────────────────────────────────────────────────────

class BookCreateSchema(BaseModel):
    """Schema for creating a new book (POST /api/books)."""
    title: str = Field(..., min_length=1, max_length=200)
    author: str = Field(..., min_length=1, max_length=100)
    year_published: int = Field(..., ge=1000, le=2100)
    isbn: str = Field(..., min_length=3, max_length=20)
    genre: str = Field(default="General", max_length=50)
    total_copies: int = Field(default=1, ge=1, le=100)

    @field_validator("title", "author")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()

    model_config = {"json_schema_extra": {
        "example": {
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "year_published": 2008,
            "isbn": "978-0132350884",
            "genre": "Programming",
            "total_copies": 3
        }
    }}


class BookUpdateSchema(BaseModel):
    """Schema for updating a book (PUT /api/books/{id})."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    author: Optional[str] = Field(None, min_length=1, max_length=100)
    genre: Optional[str] = Field(None, max_length=50)
    total_copies: Optional[int] = Field(None, ge=1, le=100)


class BookResponseSchema(BaseModel):
    """Schema for book API responses."""
    id: str
    title: str
    author: str
    year_published: int
    isbn: str
    genre: str
    available_copies: int
    total_copies: int
    is_available: bool
    item_type: str = "Book"

    model_config = {"from_attributes": True}
