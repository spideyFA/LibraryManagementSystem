"""
utils/helpers.py
================
Utility functions and helper classes.

OOP Concepts:
- STATIC METHODS: Utility functions grouped in classes for namespace organization
- CLASS METHODS: Alternative constructors and factory methods
- ENCAPSULATION: Internal logic hidden behind clean interfaces
"""

from datetime import datetime, timezone
from typing import Any
from bson import ObjectId


class DateTimeHelper:
    """
    Utility class for date/time operations.
    All methods are static — no instance needed.
    Groups related utility functions in a class namespace.
    """

    @staticmethod
    def now_utc() -> datetime:
        """Return the current UTC datetime."""
        return datetime.now(timezone.utc)

    @staticmethod
    def days_between(start: datetime, end: datetime) -> int:
        """Calculate the number of days between two datetimes."""
        delta = end - start
        return max(0, delta.days)

    @staticmethod
    def days_overdue(due_date: datetime) -> int:
        """
        Calculate how many days past the due date we are.
        Returns 0 if not yet overdue.
        """
        now = datetime.now(timezone.utc)
        if due_date.tzinfo is None:
            due_date = due_date.replace(tzinfo=timezone.utc)
        delta = now - due_date
        return max(0, delta.days)

    @staticmethod
    def format_date(dt: datetime) -> str:
        """Format a datetime for display."""
        return dt.strftime("%B %d, %Y")


class MongoHelper:
    """
    Utility class for MongoDB document operations.

    STATIC METHODS: These don't need any instance state.
    They're grouped in a class purely for logical organization.
    """

    @staticmethod
    def is_valid_object_id(oid: str) -> bool:
        """Check if a string is a valid MongoDB ObjectId."""
        try:
            ObjectId(oid)
            return True
        except Exception:
            return False

    @staticmethod
    def serialize_doc(doc: dict) -> dict:
        """
        Convert a MongoDB document to a JSON-serializable dict.
        Converts ObjectId → string and datetime → ISO string.
        """
        if doc is None:
            return {}
        result = {}
        for key, value in doc.items():
            if key == "_id":
                result["id"] = str(value)
            elif isinstance(value, ObjectId):
                result[key] = str(value)
            elif isinstance(value, datetime):
                result[key] = value.isoformat()
            elif isinstance(value, dict):
                result[key] = MongoHelper.serialize_doc(value)
            elif isinstance(value, list):
                result[key] = [
                    MongoHelper.serialize_doc(i) if isinstance(i, dict) else i
                    for i in value
                ]
            else:
                result[key] = value
        return result

    @staticmethod
    def serialize_docs(docs: list[dict]) -> list[dict]:
        """Serialize a list of MongoDB documents."""
        return [MongoHelper.serialize_doc(doc) for doc in docs]


class ResponseBuilder:
    """
    Builds consistent API response structures.

    Demonstrates ENCAPSULATION: Hides response formatting logic.
    Using CLASS METHODS as factory methods for different response types.
    """

    @classmethod
    def success(cls, data: Any = None, message: str = "Success") -> dict:
        """Build a success response."""
        return {
            "status": "success",
            "message": message,
            "data": data,
        }

    @classmethod
    def error(cls, message: str, code: int = 400) -> dict:
        """Build an error response."""
        return {
            "status": "error",
            "message": message,
            "data": None,
        }

    @classmethod
    def paginated(cls, items: list, total: int, page: int, limit: int) -> dict:
        """Build a paginated list response."""
        return {
            "status": "success",
            "data": items,
            "pagination": {
                "total": total,
                "page": page,
                "limit": limit,
                "pages": (total + limit - 1) // limit,
            }
        }
