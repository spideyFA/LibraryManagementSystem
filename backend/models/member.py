"""
models/member.py
================
Member and PremiumMember classes.

OOP Concepts:
- ENCAPSULATION: Private email, password hash
- SINGLE INHERITANCE: PremiumMember extends Member
- MULTIPLE INHERITANCE: PremiumMember(Member, DigitalAccessMixin)
- POLYMORPHISM: get_borrow_limit(), get_loan_duration() differ by member type
- PROPERTIES: Controlled attribute access
- STATIC METHODS: Input validation utilities
- CLASS METHODS: Factory from_dict() pattern
"""

import re
import hashlib
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator, EmailStr
from .base import DigitalAccessMixin


# ─────────────────────────────────────────────────────────────────────────────
# MEMBER CLASS
# ─────────────────────────────────────────────────────────────────────────────

class Member:
    """
    Represents a library member.

    OOP Concepts:
    - ENCAPSULATION: __email and __password_hash are private
    - PROPERTIES: email exposed via @property with validation in setter
    - STATIC METHODS: validate_email(), hash_password() — utility methods
      that don't need access to instance state
    - MAGIC METHODS: __str__, __repr__, __eq__
    """

    MEMBERSHIP_TYPES = ("regular", "premium")

    def __init__(
        self,
        name: str,
        email: str,
        phone: str = "",
        membership_type: str = "regular",
        member_id: Optional[str] = None,
    ):
        # ENCAPSULATION: private attributes
        self.__member_id: Optional[str] = member_id
        self.__email: str = self._validate_email(email)
        self.__created_at: datetime = datetime.utcnow()

        # Protected attributes
        self._name: str = name.strip()
        self._phone: str = phone
        self._membership_type: str = membership_type
        self._is_active: bool = True
        self._total_books_borrowed: int = 0

    # ── Properties ──────────────────────────────────────────────────────────

    @property
    def member_id(self) -> Optional[str]:
        return self.__member_id

    @member_id.setter
    def member_id(self, value: str):
        if self.__member_id is not None:
            raise AttributeError("member_id cannot be changed once set.")
        self.__member_id = value

    @property
    def email(self) -> str:
        return self.__email

    @email.setter
    def email(self, value: str):
        """Validate email before allowing update."""
        self.__email = self._validate_email(value)

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str):
        if not value.strip():
            raise ValueError("Name cannot be empty.")
        self._name = value.strip()

    @property
    def phone(self) -> str:
        return self._phone

    @property
    def membership_type(self) -> str:
        return self._membership_type

    @property
    def is_active(self) -> bool:
        return self._is_active

    @property
    def created_at(self) -> datetime:
        return self.__created_at

    @property
    def total_books_borrowed(self) -> int:
        return self._total_books_borrowed

    # ── POLYMORPHISM: These are overridden in PremiumMember ─────────────────

    def get_borrow_limit(self) -> int:
        """
        POLYMORPHISM: Regular members can borrow up to 3 books.
        PremiumMember overrides this to return 10.
        """
        return 3

    def get_loan_duration(self) -> int:
        """
        POLYMORPHISM: Regular members get 14-day loans.
        PremiumMember overrides to return 30.
        """
        return 14

    def get_membership_benefits(self) -> list[str]:
        """
        POLYMORPHISM: Regular member benefits list.
        PremiumMember extends this with more benefits.
        """
        return [
            f"Borrow up to {self.get_borrow_limit()} books at a time",
            f"{self.get_loan_duration()}-day loan period",
            "Access to physical collection",
        ]

    # ── STATIC METHODS: Utilities that don't need 'self' ────────────────────

    @staticmethod
    def _validate_email(email: str) -> str:
        """
        STATIC METHOD: Validates email format.
        Static because it's a pure utility — doesn't use instance state.
        """
        pattern = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
        if not re.match(pattern, email.strip()):
            raise ValueError(f"Invalid email address: '{email}'")
        return email.strip().lower()

    @staticmethod
    def hash_password(password: str) -> str:
        """
        STATIC METHOD: Hash a password using SHA-256.
        Demonstrates static method for utility operations.
        """
        return hashlib.sha256(password.encode()).hexdigest()

    @staticmethod
    def validate_phone(phone: str) -> bool:
        """STATIC METHOD: Validate phone number format."""
        cleaned = re.sub(r"[\s\-\(\)]", "", phone)
        return cleaned.isdigit() and 7 <= len(cleaned) <= 15

    # ── CLASS METHOD: Factory Pattern ────────────────────────────────────────

    @classmethod
    def from_dict(cls, data: dict) -> "Member":
        """
        CLASS METHOD: Create a Member from a dictionary (e.g., MongoDB doc).
        Factory pattern — alternative constructor.
        """
        return cls(
            name=data["name"],
            email=data["email"],
            phone=data.get("phone", ""),
            membership_type=data.get("membership_type", "regular"),
            member_id=str(data.get("_id", "")),
        )

    def record_borrow(self):
        """Increment the borrow counter."""
        self._total_books_borrowed += 1

    def deactivate(self):
        """Deactivate the member account."""
        self._is_active = False

    def to_dict(self) -> dict:
        """Serialize member to a MongoDB-compatible dict."""
        return {
            "name": self._name,
            "email": self.__email,
            "phone": self._phone,
            "membership_type": self._membership_type,
            "is_active": self._is_active,
            "total_books_borrowed": self._total_books_borrowed,
        }

    def get_display_info(self) -> dict:
        return {
            "id": self.__member_id,
            "name": self._name,
            "email": self.__email,
            "phone": self._phone,
            "membership_type": self._membership_type,
            "is_active": self._is_active,
            "borrow_limit": self.get_borrow_limit(),
            "loan_duration_days": self.get_loan_duration(),
            "total_books_borrowed": self._total_books_borrowed,
            "benefits": self.get_membership_benefits(),
        }

    # ── Magic Methods ────────────────────────────────────────────────────────

    def __str__(self) -> str:
        return f"Member: {self._name} ({self.__email}) [{self._membership_type.upper()}]"

    def __repr__(self) -> str:
        return f"Member(name={self._name!r}, email={self.__email!r}, type={self._membership_type!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Member):
            return NotImplemented
        return self.__email == other.email

    def __hash__(self) -> int:
        return hash(self.__email)


# ─────────────────────────────────────────────────────────────────────────────
# PREMIUM MEMBER — Multiple Inheritance
# ─────────────────────────────────────────────────────────────────────────────

class PremiumMember(Member, DigitalAccessMixin):
    """
    Premium library member with extra privileges.

    MULTIPLE INHERITANCE: Inherits from BOTH Member and DigitalAccessMixin.
    - From Member: all membership functionality
    - From DigitalAccessMixin: digital download capabilities

    POLYMORPHISM: Overrides get_borrow_limit(), get_loan_duration(),
    and get_membership_benefits() with premium values.

    Python MRO (Method Resolution Order) ensures correct super() chaining:
    PremiumMember → Member → DigitalAccessMixin → object
    """

    def __init__(
        self,
        name: str,
        email: str,
        phone: str = "",
        member_id: Optional[str] = None,
    ):
        # super() follows MRO — initializes both Member and DigitalAccessMixin
        super().__init__(
            name=name,
            email=email,
            phone=phone,
            membership_type="premium",
            member_id=member_id,
        )
        self._priority_reservation: bool = True

    # ── POLYMORPHISM: Override parent methods ────────────────────────────────

    def get_borrow_limit(self) -> int:
        """
        POLYMORPHISM: Premium members can borrow 10 books (vs 3 for regular).
        Same method name, completely different behavior.
        """
        return 10

    def get_loan_duration(self) -> int:
        """
        POLYMORPHISM: Premium members get 30-day loans (vs 14 days for regular).
        """
        return 30

    def get_membership_benefits(self) -> list[str]:
        """
        POLYMORPHISM: Extends parent benefits with premium-specific perks.
        Calls super() to reuse the parent list, then appends more.
        """
        base_benefits = super().get_membership_benefits()
        return base_benefits + [
            "Digital e-book access",
            f"{self._digital_downloads_remaining} monthly e-book downloads",  # From Mixin
            "Priority reservation queue",
            "Extended loan duration",
        ]

    def get_display_info(self) -> dict:
        """Extends parent display info with digital access info."""
        info = super().get_display_info()
        info.update(self.get_digital_info())   # From DigitalAccessMixin
        info["priority_reservation"] = self._priority_reservation
        return info

    @classmethod
    def from_dict(cls, data: dict) -> "PremiumMember":
        return cls(
            name=data["name"],
            email=data["email"],
            phone=data.get("phone", ""),
            member_id=str(data.get("_id", "")),
        )

    def __str__(self) -> str:
        return f"⭐ Premium Member: {self.name} ({self.email})"


# ─────────────────────────────────────────────────────────────────────────────
# PYDANTIC SCHEMAS
# ─────────────────────────────────────────────────────────────────────────────

class MemberCreateSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., description="Valid email address")
    phone: str = Field(default="", max_length=20)
    membership_type: str = Field(default="regular", pattern="^(regular|premium)$")

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return v.strip()

    model_config = {"json_schema_extra": {
        "example": {
            "name": "Alice Johnson",
            "email": "alice@example.com",
            "phone": "+880-1700-000000",
            "membership_type": "regular"
        }
    }}


class MemberUpdateSchema(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    membership_type: Optional[str] = Field(None, pattern="^(regular|premium)$")


class MemberResponseSchema(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    membership_type: str
    is_active: bool
    borrow_limit: int
    loan_duration_days: int
    total_books_borrowed: int
    benefits: list[str]

    model_config = {"from_attributes": True}
