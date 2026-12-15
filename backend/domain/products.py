"""Product, flash-deal inheritance, and category aggregation models."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any

from backend.domain.money import Money


@dataclass(frozen=True)
class ProductSpec:
    """Immutable specification object used to construct a Product."""

    sku: str
    title: str
    description: str
    category_path: str
    manufacturer: str
    base_price: Money
    original_price: Money
    stock: int
    rating: float = 4.8
    sold_count: int = 0
    variants: tuple[str, ...] = ("Standard",)
    image_path: str = "/assets/products/electronics.svg"


@dataclass(frozen=True)
class FlashDealSpec:
    """Immutable specification for a time-boxed flash-deal discount."""

    flash_discount_pct: float
    expires_epoch: int


class Product:
    """Factory-direct catalog product with encapsulated pricing and stock."""

    def __init__(self, spec: ProductSpec) -> None:
        """Construct and validate a Product from a ProductSpec.

        Args:
            spec: Immutable product specification.

        Raises:
            ValueError: If price invariants or stock invariants are violated.
        """
        if not spec.sku or not spec.title:
            raise ValueError("Product sku and title must be non-empty.")
        if spec.base_price.cents <= 0:
            raise ValueError("base_price must be strictly positive.")
        if spec.original_price < spec.base_price:
            raise ValueError("original_price cannot be less than base_price.")
        if spec.stock < 0:
            raise ValueError("stock cannot be negative.")

        self._sku: str = spec.sku
        self._title: str = spec.title
        self._description: str = spec.description
        self._category_path: str = spec.category_path
        self._manufacturer: str = spec.manufacturer
        self.__base_price: Money = spec.base_price
        self.__original_price: Money = spec.original_price
        self._stock: int = spec.stock
        self._rating: float = spec.rating
        self._sold_count: int = spec.sold_count
        self._variants: tuple[str, ...] = tuple(spec.variants)
        self._image_path: str = spec.image_path

    @property
    def sku(self) -> str:
        """Return unique product SKU."""
        return self._sku

    @property
    def title(self) -> str:
        """Return product title."""
        return self._title

    @property
    def description(self) -> str:
        """Return product description."""
        return self._description

    @property
    def category_path(self) -> str:
        """Return hierarchical category path."""
        return self._category_path

    @property
    def manufacturer(self) -> str:
        """Return factory/manufacturer name."""
        return self._manufacturer

    @property
    def base_price(self) -> Money:
        """Return encapsulated base price."""
        return self.__base_price

    @property
    def original_price(self) -> Money:
        """Return encapsulated original list price."""
        return self.__original_price

    @property
    def stock(self) -> int:
        """Return available inventory count."""
        return self._stock

    @property
    def rating(self) -> float:
        """Return average product rating."""
        return self._rating

    @property
    def sold_count(self) -> int:
        """Return cumulative units sold."""
        return self._sold_count

    @property
    def variants(self) -> tuple[str, ...]:
        """Return available variant labels."""
        return self._variants

    @property
    def image_path(self) -> str:
        """Return local asset path for product artwork."""
        return self._image_path

    def effective_price(self) -> Money:
        """Return current selling price for a standard product."""
        return self.__base_price

    def discount_percent(self) -> int:
        """Compute rounded percentage discount off ``original_price``."""
        if self.__original_price.cents <= 0:
            return 0
        savings = self.__original_price.cents - self.__base_price.cents
        return round((savings / self.__original_price.cents) * 100)

    def reserve_stock(self, qty: int) -> None:
        """Decrement stock by ``qty`` when sufficient inventory exists."""
        if qty <= 0:
            raise ValueError("Reserve quantity must be positive.")
        if qty > self._stock:
            raise ValueError("Insufficient stock available to reserve.")
        self._stock -= qty

    def restock(self, qty: int) -> None:
        """Increase available stock by positive ``qty``."""
        if qty <= 0:
            raise ValueError("Restock quantity must be positive.")
        self._stock += qty


class FlashDealProduct(Product):
    """Product subclass applying a time-limited flash discount."""

    def __init__(self, spec: ProductSpec, deal: FlashDealSpec) -> None:
        """Construct a FlashDealProduct from product and deal specs.

        Raises:
            ValueError: If ``flash_discount_pct`` is not in ``(0, 90]``.
        """
        super().__init__(spec)
        if deal.flash_discount_pct <= 0.0 or deal.flash_discount_pct > 90.0:
            raise ValueError(
                "flash_discount_pct must be > 0 and <= 90."
            )
        self._flash_discount_pct: float = deal.flash_discount_pct
        self._expires_epoch: int = deal.expires_epoch

    @property
    def flash_discount_pct(self) -> float:
        """Return configured extra flash-deal discount percentage."""
        return self._flash_discount_pct

    @property
    def expires_epoch(self) -> int:
        """Return UNIX timestamp when the flash deal expires."""
        return self._expires_epoch

    def is_active(self, now_epoch: int | None = None) -> bool:
        """Return True if the flash deal has not yet expired."""
        current = int(time.time()) if now_epoch is None else now_epoch
        return current < self._expires_epoch

    def effective_price(self, now_epoch: int | None = None) -> Money:
        """Return flash-discounted price if active, else base price."""
        if self.is_active(now_epoch=now_epoch):
            return self.base_price.apply_percent(self._flash_discount_pct)
        return self.base_price

    def discount_percent(self, now_epoch: int | None = None) -> int:
        """Return total discount percentage relative to ``original_price``."""
        if self.original_price.cents <= 0:
            return 0
        effective = self.effective_price(now_epoch=now_epoch)
        savings = self.original_price.cents - effective.cents
        return round((savings / self.original_price.cents) * 100)


class CategoryNode:
    """Tree node aggregating subcategories and associated product SKUs."""

    def __init__(self, slug: str, name: str) -> None:
        """Initialize a CategoryNode with slug, display name, and children."""
        if not slug or not name:
            raise ValueError("Category slug and name must be non-empty.")
        self.slug: str = slug
        self.name: str = name
        self.children: list[CategoryNode] = []
        self.product_skus: list[str] = []

    def add_child(self, node: CategoryNode) -> None:
        """Attach a child CategoryNode to this category."""
        self.children.append(node)

    def add_sku(self, sku: str) -> None:
        """Register a product SKU under this category node."""
        if not sku:
            raise ValueError("SKU must be non-empty.")
        if sku not in self.product_skus:
            self.product_skus.append(sku)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the category subtree into nested dictionaries."""
        return {
            "slug": self.slug,
            "name": self.name,
            "product_skus": list(self.product_skus),
            "children": [child.to_dict() for child in self.children],
        }
