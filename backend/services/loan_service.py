"""
services/loan_service.py
========================
Service layer for loan operations: borrowing, returning, fines.

OOP Concepts:
- POLYMORPHISM: Fine calculation differs by item type (Book vs Magazine)
- ENCAPSULATION: Loan logic is contained in this service
- CLASSES & OBJECTS: Loan is a structured data object
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from bson import ObjectId
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorDatabase

from utils.helpers import MongoHelper, DateTimeHelper
from services.book_service import BookService


class LoanCreateSchema(BaseModel):
    book_id: str = Field(..., description="ID of the book to borrow")
    member_id: str = Field(..., description="ID of the borrowing member")

    model_config = {"json_schema_extra": {
        "example": {
            "book_id": "665abc123def456789012345",
            "member_id": "665abc999aaa456789099999"
        }
    }}


class LoanService:
    """
    Service class managing the lifecycle of a library loan.

    A Loan represents the relationship between a Member and a LibraryItem.
    POLYMORPHISM: When a book is returned, the fine is calculated using
    the book's own calculate_fine() method — different for Book vs Magazine.
    """

    COLLECTION = "loans"

    def __init__(self, db: AsyncIOMotorDatabase):
        self._db = db
        self._collection = db[self.COLLECTION]
        self._book_service = BookService(db)

    # ── BORROW ───────────────────────────────────────────────────────────────

    async def borrow_book(self, schema: LoanCreateSchema) -> dict:
        """
        Process a book borrowing transaction.

        Steps:
        1. Validate book and member exist
        2. Check book availability
        3. Check member's borrow limit
        4. Checkout one copy (atomic DB operation)
        5. Create a loan record
        """
        # Validate book exists and is available
        book_doc = await self._db["books"].find_one({"_id": ObjectId(schema.book_id)})
        if not book_doc:
            raise ValueError("Book not found.")
        if book_doc.get("available_copies", 0) <= 0:
            raise ValueError(f"No available copies of '{book_doc['title']}'.")

        # Validate member exists and is active
        member_doc = await self._db["members"].find_one({"_id": ObjectId(schema.member_id)})
        if not member_doc:
            raise ValueError("Member not found.")
        if not member_doc.get("is_active", True):
            raise ValueError("Member account is not active.")

        # Check if member already has this book
        existing_loan = await self._collection.find_one({
            "member_id": schema.member_id,
            "book_id": schema.book_id,
            "status": "active",
        })
        if existing_loan:
            raise ValueError("This member already has an active loan for this book.")

        # Check borrow limit based on membership type
        # POLYMORPHISM: The limit differs by membership type
        borrow_limit = 10 if member_doc.get("membership_type") == "premium" else 3
        active_loans = await self._collection.count_documents({
            "member_id": schema.member_id,
            "status": "active",
        })
        if active_loans >= borrow_limit:
            raise ValueError(
                f"Member has reached their borrow limit ({borrow_limit} books). "
                "Please return a book before borrowing more."
            )

        # Determine loan duration based on membership type
        loan_days = 30 if member_doc.get("membership_type") == "premium" else 14

        # Atomically decrement available_copies
        success = await self._book_service.checkout_copy(schema.book_id)
        if not success:
            raise ValueError("Could not checkout book. Please try again.")

        # Create the loan record
        now = DateTimeHelper.now_utc()
        loan_doc = {
            "book_id": schema.book_id,
            "member_id": schema.member_id,
            "book_title": book_doc["title"],
            "book_author": book_doc["author"],
            "member_name": member_doc["name"],
            "member_email": member_doc["email"],
            "item_type": book_doc.get("item_type", "Book"),
            "borrowed_at": now,
            "due_date": now + timedelta(days=loan_days),
            "returned_at": None,
            "fine_amount": 0.0,
            "fine_paid": False,
            "status": "active",  # "active" | "returned" | "overdue"
        }

        result = await self._collection.insert_one(loan_doc)
        loan_doc["_id"] = result.inserted_id

        # Increment member's total_books_borrowed counter
        await self._db["members"].update_one(
            {"_id": ObjectId(schema.member_id)},
            {"$inc": {"total_books_borrowed": 1}}
        )

        return MongoHelper.serialize_doc(loan_doc)

    # ── RETURN ───────────────────────────────────────────────────────────────

    async def return_book(self, loan_id: str) -> dict:
        """
        Process a book return.

        POLYMORPHISM IN ACTION:
        Fine is calculated using BookService.calculate_fine_for_doc(),
        which internally instantiates the correct class (Book or Magazine)
        and calls calculate_fine() — each with its own rate.
        """
        if not MongoHelper.is_valid_object_id(loan_id):
            raise ValueError("Invalid loan ID.")

        loan = await self._collection.find_one({"_id": ObjectId(loan_id)})
        if not loan:
            raise ValueError("Loan not found.")
        if loan.get("status") != "active":
            raise ValueError("This loan has already been returned.")

        # Calculate overdue fine
        now = DateTimeHelper.now_utc()
        due_date = loan["due_date"]
        if due_date.tzinfo is None:
            due_date = due_date.replace(tzinfo=timezone.utc)

        days_overdue = DateTimeHelper.days_overdue(due_date)

        # Fetch the book document for fine calculation
        book_doc = await self._db["books"].find_one({"_id": ObjectId(loan["book_id"])})
        fine = 0.0
        if book_doc and days_overdue > 0:
            # POLYMORPHISM: calculate_fine() rate differs by item type
            fine = BookService.calculate_fine_for_doc(book_doc, days_overdue)

        # Update loan to "returned"
        await self._collection.update_one(
            {"_id": ObjectId(loan_id)},
            {"$set": {
                "status": "returned",
                "returned_at": now,
                "fine_amount": fine,
            }}
        )

        # Return the copy to inventory
        await self._book_service.checkin_copy(loan["book_id"])

        updated_loan = await self._collection.find_one({"_id": ObjectId(loan_id)})
        return MongoHelper.serialize_doc(updated_loan)

    # ── READ ─────────────────────────────────────────────────────────────────

    async def get_all_loans(self, status: Optional[str] = None) -> list[dict]:
        """Get all loans, optionally filtered by status."""
        query = {}
        if status:
            query["status"] = status
        cursor = self._collection.find(query).sort("borrowed_at", -1)
        docs = await cursor.to_list(length=100)
        return MongoHelper.serialize_docs(docs)

    async def get_member_loans(self, member_id: str) -> list[dict]:
        """Get all loans for a specific member."""
        cursor = self._collection.find({"member_id": member_id}).sort("borrowed_at", -1)
        docs = await cursor.to_list(length=50)
        return MongoHelper.serialize_docs(docs)

    async def get_loan_by_id(self, loan_id: str) -> Optional[dict]:
        if not MongoHelper.is_valid_object_id(loan_id):
            return None
        doc = await self._collection.find_one({"_id": ObjectId(loan_id)})
        return MongoHelper.serialize_doc(doc) if doc else None

    async def get_overdue_loans(self) -> list[dict]:
        """Return all currently overdue loans."""
        now = DateTimeHelper.now_utc()
        cursor = self._collection.find({
            "status": "active",
            "due_date": {"$lt": now},
        })
        docs = await cursor.to_list(length=100)
        # Enrich with calculated fine
        results = []
        for doc in docs:
            serialized = MongoHelper.serialize_doc(doc)
            due_date = doc["due_date"]
            if due_date.tzinfo is None:
                due_date = due_date.replace(tzinfo=timezone.utc)
            serialized["days_overdue"] = DateTimeHelper.days_overdue(due_date)
            results.append(serialized)
        return results

    async def count_active_loans(self) -> int:
        return await self._collection.count_documents({"status": "active"})

    async def count_overdue_loans(self) -> int:
        now = DateTimeHelper.now_utc()
        return await self._collection.count_documents({
            "status": "active",
            "due_date": {"$lt": now},
        })
