"""Pydantic models: the shape of data going into and out of the API.

FastAPI uses these to validate request bodies (bad input -> automatic 422
response), to filter responses, and to generate the /docs page.
"""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

# Must match the ENUM in alembic/versions/0001_initial_schema.py.
ProductStatus = Literal["active", "inactive"]

# Decimal keeps money exact in Python (0.1 + 0.2 == 0.3). Constraints mirror
# DECIMAL(10,2) in MySQL. In JSON it is sent as a number (19.99) rather than
# Pydantic's default for Decimal, which is a string ("19.99").
Price = Annotated[
    Decimal,
    Field(ge=0, max_digits=10, decimal_places=2),
    PlainSerializer(float, return_type=float, when_used="json"),
]


class ProductBase(BaseModel):
    """Fields shared by create and read."""

    model_config = ConfigDict(str_strip_whitespace=True)  # "  Pen " -> "Pen"

    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    price: Price
    status: ProductStatus = "active"


class ProductCreate(ProductBase):
    """Request body for POST /products."""


class ProductUpdate(BaseModel):
    """Request body for PATCH /products/{id}. Every field is optional:
    only the fields the client sends are changed."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None  # sending null clears the description
    price: Price | None = None
    status: ProductStatus | None = None

    @field_validator("name", "price", "status", mode="before")
    @classmethod
    def reject_null(cls, value):
        # These columns are NOT NULL in MySQL. Omitting them is fine;
        # explicitly sending null is not.
        if value is None:
            raise ValueError("cannot be null")
        return value


class ProductOut(ProductBase):
    """Response body: a product as stored in the database."""

    id: int


# ---- Auth --------------------------------------------------------------------
UserRole = Literal["admin", "customer"]  # must match the ENUM in the initial Alembic migration

# A simple shape check (something@something.tld). Full email validation needs an
# extra package; this is enough to catch typos.
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class LoginRequest(BaseModel):
    """Request body for POST /auth/login."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: str = Field(max_length=255, pattern=EMAIL_PATTERN)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class Token(BaseModel):
    """Response body for a successful login."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until the token expires


class UserOut(BaseModel):
    """A user as returned by the API. Never includes the password hash."""

    id: int
    email: str
    role: UserRole
    is_active: bool
