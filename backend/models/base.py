"""
models/base.py
==============
Abstract base classes and mixins for the library system.

OOP Concepts Demonstrated:
- Abstraction: AbstractLibraryItem defines a contract all items must follow
- Encapsulation: Private attributes with @property accessors
- Mixin: DigitalAccessMixin adds optional behavior via multiple inheritance
- Magic Methods: __str__, __repr__, __eq__, __lt__
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional


# ─────────────────────────────────────────────────────────────────────────────
# ABSTRACTION: Abstract Base Class
# ─────────────────────────────────────────────────────────────────────────────

class AbstractLibraryItem(ABC):
    """
    Abstract base class for all library items (books, magazines, etc.).

    This class CANNOT be instantiated directly — it defines a contract that
    every concrete library item MUST fulfill by implementing abstract methods.

    This is ABSTRACTION: hiding implementation details behind a common interface.
    """

    @abstractmethod
    def calculate_fine(self, days_overdue: int) -> float:
        """
        Calculate the overdue fine for this item.
        Each item type has different fine rates — must be implemented by subclasses.
        """
        pass

    @abstractmethod
    def get_item_type(self) -> str:
        """Return the type label for this item (e.g., 'Book', 'Magazine')."""
        pass

    @abstractmethod
    def get_display_info(self) -> dict:
        """Return a dictionary of display-friendly information about the item."""
        pass


# ─────────────────────────────────────────────────────────────────────────────
# MIXIN: DigitalAccessMixin
# Used in multiple inheritance with PremiumMember
# ─────────────────────────────────────────────────────────────────────────────

class DigitalAccessMixin:
    """
    Mixin class that adds digital resource access behavior.

    MIXIN / MULTIPLE INHERITANCE:
    This is NOT a standalone class. It's designed to be combined with another
    class (like Member) to add extra capabilities without full inheritance.

    Example: PremiumMember(Member, DigitalAccessMixin)
    """

    def __init__(self, *args, **kwargs):
        # Pass arguments up the MRO chain (important for cooperative inheritance)
        super().__init__(*args, **kwargs)
        self._digital_access: bool = True
        self._digital_downloads_remaining: int = 20

    @property
    def digital_access(self) -> bool:
        """Whether this member has digital access."""
        return self._digital_access

    def download_ebook(self, book_title: str) -> str:
        """
        Simulate downloading a digital book.
        Decrements the download counter.
        """
        if not self._digital_access:
            return "No digital access."
        if self._digital_downloads_remaining <= 0:
            return "Monthly download limit reached."
        self._digital_downloads_remaining -= 1
        return (
            f"Downloaded '{book_title}'. "
            f"Downloads remaining: {self._digital_downloads_remaining}"
        )

    def get_digital_info(self) -> dict:
        """Return digital access details."""
        return {
            "digital_access": self._digital_access,
            "downloads_remaining": self._digital_downloads_remaining,
        }


# ─────────────────────────────────────────────────────────────────────────────
# BASE CONCRETE CLASS: LibraryItem
# ─────────────────────────────────────────────────────────────────────────────

class LibraryItem(AbstractLibraryItem):
    """
    Concrete base for library items. Extends AbstractLibraryItem.

    OOP Concepts:
    - ENCAPSULATION: __item_id, __created_at are private (name-mangled)
    - PROPERTIES: Controlled read access via @property
    - MAGIC METHODS: __str__, __repr__, __eq__, __lt__
    - INHERITANCE: Provides shared behavior for Book and Magazine
    """

    def __init__(
        self,
        title: str,
        author: str,
        year_published: int,
        available_copies: int = 1,
        total_copies: int = 1,
        item_id: Optional[str] = None,
    ):
        # ENCAPSULATION: Private attributes (name-mangling with __)
        self.__item_id: Optional[str] = item_id
        self.__created_at: datetime = datetime.utcnow()

        # Protected attributes (convention: single underscore = "internal use")
        self._title: str = title
        self._author: str = author
        self._year_published: int = year_published
        self._available_copies: int = available_copies
        self._total_copies: int = total_copies

    # ── Properties (Encapsulation: controlled read access) ──────────────────

    @property
    def item_id(self) -> Optional[str]:
        return self.__item_id

    @item_id.setter
    def item_id(self, value: str):
        """Allow setting item_id only once (when saved to DB)."""
        if self.__item_id is not None:
            raise AttributeError("item_id cannot be changed once set.")
        self.__item_id = value

    @property
    def created_at(self) -> datetime:
        return self.__created_at

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        if not value.strip():
            raise ValueError("Title cannot be empty.")
        self._title = value.strip()

    @property
    def author(self) -> str:
        return self._author

    @author.setter
    def author(self, value: str):
        if not value.strip():
            raise ValueError("Author cannot be empty.")
        self._author = value.strip()

    @property
    def year_published(self) -> int:
        return self._year_published

    @property
    def available_copies(self) -> int:
        return self._available_copies

    @property
    def total_copies(self) -> int:
        return self._total_copies

    @property
    def is_available(self) -> bool:
        """True if at least one copy is available to borrow."""
        return self._available_copies > 0

    # ── Inventory Methods ───────────────────────────────────────────────────

    def checkout(self) -> bool:
        """
        Reduce available copies by 1 when a book is borrowed.
        Returns True on success, False if none available.
        """
        if self._available_copies > 0:
            self._available_copies -= 1
            return True
        return False

    def checkin(self) -> bool:
        """
        Increase available copies by 1 when a book is returned.
        Returns True on success.
        """
        if self._available_copies < self._total_copies:
            self._available_copies += 1
            return True
        return False

    # ── Magic Methods ───────────────────────────────────────────────────────

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"[{self.get_item_type()}] '{self._title}' by {self._author} ({self._year_published})"

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return (
            f"{self.__class__.__name__}("
            f"title={self._title!r}, "
            f"author={self._author!r}, "
            f"year={self._year_published})"
        )

    def __eq__(self, other: object) -> bool:
        """Two items are equal if they share the same ID."""
        if not isinstance(other, LibraryItem):
            return NotImplemented
        return self.__item_id == other.__item_id  # type: ignore[attr-defined]

    def __lt__(self, other: "LibraryItem") -> bool:
        """Support sorting by title."""
        return self._title.lower() < other._title.lower()

    # ── Abstract method implementations ────────────────────────────────────
    # These are overridden in subclasses for POLYMORPHISM

    def get_display_info(self) -> dict:
        return {
            "id": self.__item_id,
            "type": self.get_item_type(),
            "title": self._title,
            "author": self._author,
            "year_published": self._year_published,
            "available_copies": self._available_copies,
            "total_copies": self._total_copies,
            "is_available": self.is_available,
        }

    # These MUST be implemented by concrete subclasses
    def calculate_fine(self, days_overdue: int) -> float:
        raise NotImplementedError("Subclasses must implement calculate_fine()")

    def get_item_type(self) -> str:
        raise NotImplementedError("Subclasses must implement get_item_type()")
