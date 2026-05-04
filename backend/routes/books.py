"""
routes/books.py
===============
FastAPI router for book endpoints.
Routes are kept thin — they delegate all logic to BookService.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from core.database import get_database
from models.book import BookCreateSchema, BookUpdateSchema
from services.book_service import BookService
from utils.helpers import ResponseBuilder

router = APIRouter(prefix="/api/books", tags=["Books"])


def get_book_service(db: AsyncIOMotorDatabase = Depends(get_database)) -> BookService:
    return BookService(db)


@router.get("/", summary="Get all books")
async def get_books(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    service: BookService = Depends(get_book_service),
):
    """Return a paginated list of all books."""
    books = await service.get_all_books(skip=skip, limit=limit)
    total = await service.count_books()
    return ResponseBuilder.paginated(books, total, skip // limit + 1, limit)


@router.get("/available", summary="Get available books")
async def get_available_books(service: BookService = Depends(get_book_service)):
    """Return books that have at least one copy available."""
    books = await service.get_available_books()
    return ResponseBuilder.success(books, f"{len(books)} available books")


@router.get("/search", summary="Search books")
async def search_books(
    q: str = Query(..., min_length=1),
    service: BookService = Depends(get_book_service),
):
    """Search books by title, author, genre, or ISBN."""
    books = await service.search_books(q)
    return ResponseBuilder.success(books, f"{len(books)} books found")


@router.get("/{book_id}", summary="Get a book by ID")
async def get_book(book_id: str, service: BookService = Depends(get_book_service)):
    book = await service.get_book_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return ResponseBuilder.success(book)


@router.post("/", summary="Add a new book", status_code=201)
async def create_book(
    schema: BookCreateSchema,
    service: BookService = Depends(get_book_service),
):
    try:
        book = await service.create_book(schema)
        return ResponseBuilder.success(book, "Book added successfully")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{book_id}", summary="Update a book")
async def update_book(
    book_id: str,
    schema: BookUpdateSchema,
    service: BookService = Depends(get_book_service),
):
    book = await service.update_book(book_id, schema)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return ResponseBuilder.success(book, "Book updated successfully")


@router.delete("/{book_id}", summary="Delete a book")
async def delete_book(book_id: str, service: BookService = Depends(get_book_service)):
    deleted = await service.delete_book(book_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Book not found")
    return ResponseBuilder.success(None, "Book deleted successfully")
