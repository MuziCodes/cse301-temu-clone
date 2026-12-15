"""Pydantic v2 request schemas for FastAPI REST endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """Buyer registration request payload."""

    email: str = Field(min_length=3)
    full_name: str = Field(min_length=1)
    password: str = Field(min_length=6)


class LoginRequest(BaseModel):
    """User login request payload."""

    email: str = Field(min_length=3)
    password: str = Field(min_length=1)


class ReviewCreateRequest(BaseModel):
    """Product review creation payload."""

    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=1)


class CartAddItemRequest(BaseModel):
    """Add item to cart payload."""

    sku: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1)
    variant: str = Field(default="Standard", min_length=1)


class CartUpdateQtyRequest(BaseModel):
    """Update cart item quantity payload."""

    quantity: int = Field(ge=1)


class ApplyCouponRequest(BaseModel):
    """Apply promotional coupon code payload."""

    code: str = Field(min_length=1)


class ShippingAddressSchema(BaseModel):
    """Checkout shipping address payload."""

    full_name: str = Field(min_length=1)
    line1: str = Field(min_length=1)
    city: str = Field(min_length=1)
    postal_code: str = Field(min_length=1)


class CheckoutRequest(BaseModel):
    """Order checkout request payload."""

    payment_method: str = Field(min_length=1)
    card_number: str | None = None
    shipping_address: ShippingAddressSchema


class AdminProductCreateRequest(BaseModel):
    """Manufacturer admin product creation payload."""

    sku: str = Field(min_length=1)
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category_slug: str = Field(min_length=1)
    manufacturer: str = Field(min_length=1)
    original_cents: int = Field(gt=0)
    base_cents: int = Field(gt=0)
    stock: int = Field(ge=0)
    is_flash_deal: bool = False
    flash_discount_pct: float = 0.0
    expires_epoch: int = 0
    variants: list[str] | None = None
    image_path: str | None = None


class AdminProductUpdateRequest(BaseModel):
    """Manufacturer admin partial product update payload."""

    title: str | None = None
    description: str | None = None
    category_slug: str | None = None
    manufacturer: str | None = None
    original_cents: int | None = None
    base_cents: int | None = None
    stock: int | None = None
    is_flash_deal: bool | None = None
    flash_discount_pct: float | None = None
    expires_epoch: int | None = None
    variants: list[str] | None = None
    image_path: str | None = None


class FaultDemoRequest(BaseModel):
    """Lab 6 fault-recovery batch settlement demo payload."""

    fail_at_index: int | None = 7


class SquadDropCreateRequest(BaseModel):
    """Create a new Group-Buy Factory Drop campaign payload."""

    sku: str = Field(min_length=1)
    max_slots: int = Field(default=10, ge=3, le=20)


class SquadSimulateWaveRequest(BaseModel):
    """Trigger simulated teammates joining a Squad Drop."""

    count: int = Field(default=3, ge=1, le=5)
    delay_seconds: float = Field(default=0.4, ge=0.0, le=2.0)
    sync: bool = False


class SquadClaimCartRequest(BaseModel):
    """Claim unlocked Squad Drop wholesale price into ShoppingCart."""

    quantity: int = Field(default=1, ge=1, le=10)
