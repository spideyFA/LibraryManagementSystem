"""
routes/loans.py
===============
FastAPI router for loan/borrowing endpoints.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Optional

from core.database import get_database
from services.loan_service import LoanService, LoanCreateSchema
from utils.helpers import ResponseBuilder

router = APIRouter(prefix="/api/loans", tags=["Loans"])


def get_loan_service(db: AsyncIOMotorDatabase = Depends(get_database)) -> LoanService:
    return LoanService(db)


@router.get("/", summary="Get all loans")
async def get_loans(
    status: Optional[str] = Query(None, pattern="^(active|returned|overdue)$"),
    service: LoanService = Depends(get_loan_service),
):
    """Get all loans, optionally filtered by status."""
    loans = await service.get_all_loans(status=status)
    return ResponseBuilder.success(loans, f"{len(loans)} loans found")


@router.get("/overdue", summary="Get overdue loans")
async def get_overdue_loans(service: LoanService = Depends(get_loan_service)):
    """Get all currently overdue active loans with days_overdue field."""
    loans = await service.get_overdue_loans()
    return ResponseBuilder.success(loans, f"{len(loans)} overdue loans")


@router.get("/member/{member_id}", summary="Get loans by member")
async def get_member_loans(member_id: str, service: LoanService = Depends(get_loan_service)):
    """Get all loans (active and returned) for a specific member."""
    loans = await service.get_member_loans(member_id)
    return ResponseBuilder.success(loans, f"{len(loans)} loans for member")


@router.get("/stats", summary="Loan statistics")
async def get_loan_stats(service: LoanService = Depends(get_loan_service)):
    """Return high-level loan statistics."""
    active = await service.count_active_loans()
    overdue = await service.count_overdue_loans()
    return ResponseBuilder.success({
        "active_loans": active,
        "overdue_loans": overdue,
    })


@router.get("/{loan_id}", summary="Get a loan by ID")
async def get_loan(loan_id: str, service: LoanService = Depends(get_loan_service)):
    loan = await service.get_loan_by_id(loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    return ResponseBuilder.success(loan)


@router.post("/borrow", summary="Borrow a book", status_code=201)
async def borrow_book(
    schema: LoanCreateSchema,
    service: LoanService = Depends(get_loan_service),
):
    """
    Borrow a book for a member.
    Checks availability, member limits, and creates a loan record.
    """
    try:
        loan = await service.borrow_book(schema)
        return ResponseBuilder.success(loan, f"Book '{loan['book_title']}' borrowed successfully!")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/return/{loan_id}", summary="Return a book")
async def return_book(loan_id: str, service: LoanService = Depends(get_loan_service)):
    """
    Return a borrowed book.
    Calculates any overdue fines using OOP polymorphism.
    """
    try:
        loan = await service.return_book(loan_id)
        fine = loan.get("fine_amount", 0.0)
        message = f"Book returned successfully!"
        if fine > 0:
            message += f" Overdue fine: ${fine:.2f}"
        return ResponseBuilder.success(loan, message)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
