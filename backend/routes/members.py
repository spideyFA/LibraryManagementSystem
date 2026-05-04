"""
routes/members.py
=================
FastAPI router for member endpoints.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from core.database import get_database
from models.member import MemberCreateSchema, MemberUpdateSchema
from services.member_service import MemberService
from utils.helpers import ResponseBuilder

router = APIRouter(prefix="/api/members", tags=["Members"])


def get_member_service(db: AsyncIOMotorDatabase = Depends(get_database)) -> MemberService:
    return MemberService(db)


@router.get("/", summary="Get all members")
async def get_members(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    service: MemberService = Depends(get_member_service),
):
    members = await service.get_all_members(skip=skip, limit=limit)
    total = await service.count_members()
    return ResponseBuilder.paginated(members, total, skip // limit + 1, limit)


@router.get("/search", summary="Search members")
async def search_members(
    q: str = Query(..., min_length=1),
    service: MemberService = Depends(get_member_service),
):
    members = await service.search_members(q)
    return ResponseBuilder.success(members, f"{len(members)} members found")


@router.get("/{member_id}", summary="Get a member by ID")
async def get_member(member_id: str, service: MemberService = Depends(get_member_service)):
    member = await service.get_member_by_id(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return ResponseBuilder.success(member)


@router.post("/", summary="Register a new member", status_code=201)
async def create_member(
    schema: MemberCreateSchema,
    service: MemberService = Depends(get_member_service),
):
    try:
        member = await service.create_member(schema)
        return ResponseBuilder.success(member, "Member registered successfully")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{member_id}", summary="Update a member")
async def update_member(
    member_id: str,
    schema: MemberUpdateSchema,
    service: MemberService = Depends(get_member_service),
):
    member = await service.update_member(member_id, schema)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return ResponseBuilder.success(member, "Member updated successfully")


@router.delete("/{member_id}", summary="Delete a member")
async def delete_member(member_id: str, service: MemberService = Depends(get_member_service)):
    deleted = await service.delete_member(member_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Member not found")
    return ResponseBuilder.success(None, "Member removed successfully")
