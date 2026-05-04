"""
services/member_service.py
==========================
Service layer for member CRUD operations.
"""

from typing import Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from models.member import Member, PremiumMember, MemberCreateSchema, MemberUpdateSchema
from utils.helpers import MongoHelper


class MemberService:
    """
    Service class for member database operations.
    Demonstrates how OOP business logic (Member vs PremiumMember)
    integrates cleanly with a database service layer.
    """

    COLLECTION = "members"

    def __init__(self, db: AsyncIOMotorDatabase):
        self._db = db
        self._collection = db[self.COLLECTION]

    # ── CREATE ───────────────────────────────────────────────────────────────

    async def create_member(self, schema: MemberCreateSchema) -> dict:
        """
        Create a new member.
        Instantiates either Member or PremiumMember based on membership_type.
        This demonstrates POLYMORPHISM: same service method, different OOP objects.
        """
        # Check for duplicate email
        existing = await self._collection.find_one({"email": schema.email.lower()})
        if existing:
            raise ValueError(f"A member with email '{schema.email}' already exists.")

        # POLYMORPHISM: Create the correct type of member object
        if schema.membership_type == "premium":
            member = PremiumMember(
                name=schema.name,
                email=schema.email,
                phone=schema.phone,
            )
        else:
            member = Member(
                name=schema.name,
                email=schema.email,
                phone=schema.phone,
                membership_type="regular",
            )

        doc = member.to_dict()
        result = await self._collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        serialized = MongoHelper.serialize_doc(doc)

        # Attach OOP-derived fields (borrow_limit, loan_duration, benefits)
        serialized.update({
            "borrow_limit": member.get_borrow_limit(),
            "loan_duration_days": member.get_loan_duration(),
            "benefits": member.get_membership_benefits(),
        })
        return serialized

    # ── READ ─────────────────────────────────────────────────────────────────

    async def get_all_members(self, skip: int = 0, limit: int = 20) -> list[dict]:
        cursor = self._collection.find({}).skip(skip).limit(limit)
        docs = await cursor.to_list(length=limit)
        results = []
        for doc in docs:
            serialized = MongoHelper.serialize_doc(doc)
            member = self._doc_to_member(doc)
            serialized.update({
                "borrow_limit": member.get_borrow_limit(),
                "loan_duration_days": member.get_loan_duration(),
                "benefits": member.get_membership_benefits(),
            })
            results.append(serialized)
        return results

    async def get_member_by_id(self, member_id: str) -> Optional[dict]:
        if not MongoHelper.is_valid_object_id(member_id):
            return None
        doc = await self._collection.find_one({"_id": ObjectId(member_id)})
        if not doc:
            return None
        serialized = MongoHelper.serialize_doc(doc)
        member = self._doc_to_member(doc)
        serialized.update({
            "borrow_limit": member.get_borrow_limit(),
            "loan_duration_days": member.get_loan_duration(),
            "benefits": member.get_membership_benefits(),
        })
        return serialized

    async def search_members(self, query: str) -> list[dict]:
        regex = {"$regex": query, "$options": "i"}
        cursor = self._collection.find({
            "$or": [{"name": regex}, {"email": regex}]
        })
        docs = await cursor.to_list(length=50)
        results = []
        for doc in docs:
            serialized = MongoHelper.serialize_doc(doc)
            member = self._doc_to_member(doc)
            serialized.update({
                "borrow_limit": member.get_borrow_limit(),
                "loan_duration_days": member.get_loan_duration(),
                "benefits": member.get_membership_benefits(),
            })
            results.append(serialized)
        return results

    async def count_members(self) -> int:
        return await self._collection.count_documents({})

    # ── UPDATE ───────────────────────────────────────────────────────────────

    async def update_member(self, member_id: str, schema: MemberUpdateSchema) -> Optional[dict]:
        if not MongoHelper.is_valid_object_id(member_id):
            return None
        updates = schema.model_dump(exclude_none=True)
        if not updates:
            return await self.get_member_by_id(member_id)

        await self._collection.update_one(
            {"_id": ObjectId(member_id)},
            {"$set": updates}
        )
        return await self.get_member_by_id(member_id)

    # ── DELETE ───────────────────────────────────────────────────────────────

    async def delete_member(self, member_id: str) -> bool:
        if not MongoHelper.is_valid_object_id(member_id):
            return False
        result = await self._collection.delete_one({"_id": ObjectId(member_id)})
        return result.deleted_count > 0

    # ── INTERNAL HELPER ──────────────────────────────────────────────────────

    @staticmethod
    def _doc_to_member(doc: dict) -> Member:
        """
        STATIC METHOD: Convert a MongoDB doc to the correct Member subclass.
        POLYMORPHISM: Returns PremiumMember or Member based on stored type.
        """
        if doc.get("membership_type") == "premium":
            return PremiumMember(
                name=doc["name"],
                email=doc["email"],
                phone=doc.get("phone", ""),
            )
        return Member(
            name=doc["name"],
            email=doc["email"],
            phone=doc.get("phone", ""),
            membership_type=doc.get("membership_type", "regular"),
        )
