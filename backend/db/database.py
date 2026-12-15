"""SQLite DatabaseManager with WAL mode and thread-safe transactions."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any

from backend.domain.functional_pipeline import CouponRule, ProductSnapshot
from backend.domain.money import Money
from backend.domain.orders import ORDER_STATUSES
from backend.domain.products import (
    CategoryNode,
    FlashDealProduct,
    FlashDealSpec,
    Product,
    ProductSpec,
)
from backend.domain.users import BuyerUser, ManufacturerAdminUser
from backend.resilience.exceptions import (
    OutOfStockError,
    PaymentGatewayError,
    ResourceNotFoundError,
    ValidationError,
)

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL,
    factory_name TEXT NOT NULL DEFAULT '',
    password_salt TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    wallet_cents INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    parent_slug TEXT,
    display_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category_slug TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    original_cents INTEGER NOT NULL,
    base_cents INTEGER NOT NULL,
    is_flash_deal INTEGER NOT NULL DEFAULT 0,
    flash_discount_pct REAL NOT NULL DEFAULT 0.0,
    expires_epoch INTEGER NOT NULL DEFAULT 0,
    stock INTEGER NOT NULL,
    rating REAL NOT NULL DEFAULT 4.8,
    sold_count INTEGER NOT NULL DEFAULT 0,
    variants_json TEXT NOT NULL,
    image_path TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL,
    user_email TEXT NOT NULL,
    author_name TEXT NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    FOREIGN KEY (sku) REFERENCES products(sku) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS wishlists (
    user_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (user_id, sku),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (sku) REFERENCES products(sku) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS coupons (
    code TEXT PRIMARY KEY,
    discount_type TEXT NOT NULL,
    value INTEGER NOT NULL,
    min_spend_cents INTEGER NOT NULL DEFAULT 0,
    label TEXT NOT NULL,
    weight INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS user_coupons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    code TEXT NOT NULL,
    acquired_at INTEGER NOT NULL,
    used INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (code) REFERENCES coupons(code) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    status TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    payment_ref TEXT NOT NULL,
    shipping_address_json TEXT NOT NULL,
    coupon_code TEXT,
    subtotal_cents INTEGER NOT NULL,
    discount_cents INTEGER NOT NULL,
    shipping_cents INTEGER NOT NULL,
    total_cents INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    title TEXT NOT NULL,
    variant TEXT NOT NULL,
    unit_cents INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_product_ratings (
    user_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    rating REAL NOT NULL,
    PRIMARY KEY (user_id, sku)
);
"""


@dataclass(frozen=True)
class UserCreateSpec:
    """Immutable specification for inserting a user row."""

    user_id: str
    email: str
    full_name: str
    role: str
    factory_name: str
    salt: str
    digest: str
    wallet_cents: int = 0


@dataclass(frozen=True)
class ProductRecordSpec:
    """Immutable specification for inserting or upserting a product row."""

    sku: str
    title: str
    description: str
    category_slug: str
    manufacturer: str
    original_cents: int
    base_cents: int
    is_flash_deal: bool
    flash_discount_pct: float
    expires_epoch: int
    stock: int
    rating: float
    sold_count: int
    variants: tuple[str, ...]
    image_path: str


@dataclass(frozen=True)
class ReviewCreateSpec:
    """Immutable specification for persisting a product review."""

    sku: str
    user_id: str
    user_email: str
    author_name: str
    rating: int
    comment: str


@dataclass(frozen=True)
class CouponRecordSpec:
    """Immutable specification for seeding or updating a coupon."""

    code: str
    discount_type: str
    value: int
    min_spend_cents: int
    label: str
    weight: int = 1


@dataclass(frozen=True)
class OrderLinePersist:
    """Immutable line item to persist atomically with an order."""

    sku: str
    title: str
    variant: str
    unit_cents: int
    quantity: int


@dataclass(frozen=True)
class OrderPersistSpec:
    """Immutable order payload for atomic checkout persistence."""

    order_id: str
    user_id: str
    status: str
    payment_method: str
    payment_ref: str
    shipping_address: dict[str, Any]
    coupon_code: str | None
    subtotal_cents: int
    discount_cents: int
    shipping_cents: int
    total_cents: int
    lines: tuple[OrderLinePersist, ...]


class DatabaseManager:
    """Thread-safe SQLite repository backing the Temu Clone platform."""

    def __init__(self, db_path: Path | str) -> None:
        """Initialize DatabaseManager and ensure parent directory exists."""
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._write_lock = threading.RLock()

    @property
    def db_path(self) -> Path:
        """Return the configured SQLite database file path."""
        return self._db_path

    @contextmanager
    def _connection(
        self, *, write: bool = False
    ) -> Iterator[sqlite3.Connection]:
        """Open a per-operation SQLite connection with WAL and FK enabled."""
        if write:
            self._write_lock.acquire()
        conn = sqlite3.connect(self._db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA journal_mode = WAL")
            yield conn
        except Exception:
            conn.rollback()
            raise
        else:
            if write:
                conn.commit()
        finally:
            conn.close()
            if write:
                self._write_lock.release()

    def init_schema(self) -> None:
        """Create all relational tables idempotently."""
        with self._connection(write=True) as conn:
            conn.executescript(_SCHEMA_SQL)

    @staticmethod
    def _user_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "user_id": str(row["user_id"]),
            "email": str(row["email"]),
            "full_name": str(row["full_name"]),
            "role": str(row["role"]),
            "factory_name": str(row["factory_name"]),
            "wallet_cents": int(row["wallet_cents"]),
            "created_at": int(row["created_at"]),
        }

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        """Fetch raw user row including credential fields by email."""
        normalized = email.strip().lower()
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE lower(email) = ?",
                (normalized,),
            ).fetchone()
        return dict(row) if row is not None else None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Fetch raw user row by user_id."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return dict(row) if row is not None else None

    def get_public_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Fetch public user projection without credential hashes."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT user_id, email, full_name, role, factory_name, "
                "wallet_cents, created_at FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return self._user_row_to_dict(row) if row is not None else None

    def to_domain_user(
        self, row: dict[str, Any]
    ) -> BuyerUser | ManufacturerAdminUser:
        """Materialize a Lab 3 BuyerUser or ManufacturerAdminUser."""
        role = str(row["role"])
        if role == "admin":
            return ManufacturerAdminUser(
                user_id=str(row["user_id"]),
                email=str(row["email"]),
                full_name=str(row["full_name"]),
                password_hash=str(row["password_hash"]),
                salt=str(row["password_salt"]),
                factory_name=str(row["factory_name"]) or "Factory Direct",
            )
        return BuyerUser(
            user_id=str(row["user_id"]),
            email=str(row["email"]),
            full_name=str(row["full_name"]),
            password_hash=str(row["password_hash"]),
            salt=str(row["password_salt"]),
            wallet_balance=Money(int(row["wallet_cents"])),
        )

    def create_user(self, spec: UserCreateSpec) -> dict[str, Any]:
        """Insert a new user row and return its public projection."""
        now = int(time.time())
        normalized_email = spec.email.strip().lower()
        with self._connection(write=True) as conn:
            existing = conn.execute(
                "SELECT user_id FROM users WHERE lower(email) = ?",
                (normalized_email,),
            ).fetchone()
            if existing is not None:
                raise ValidationError(
                    "An account with this email already exists.",
                    details={"email": normalized_email},
                )
            conn.execute(
                "INSERT INTO users (user_id, email, full_name, role, "
                "factory_name, password_salt, password_hash, wallet_cents, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    spec.user_id,
                    normalized_email,
                    spec.full_name.strip(),
                    spec.role,
                    spec.factory_name,
                    spec.salt,
                    spec.digest,
                    spec.wallet_cents,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT user_id, email, full_name, role, factory_name, "
                "wallet_cents, created_at FROM users WHERE user_id = ?",
                (spec.user_id,),
            ).fetchone()
        if row is None:
            raise ValidationError("Failed to persist user.")
        return self._user_row_to_dict(row)

    def upsert_user_seed(self, spec: UserCreateSpec) -> None:
        """Insert a seed user if the email does not already exist."""
        normalized_email = spec.email.strip().lower()
        with self._connection(write=True) as conn:
            existing = conn.execute(
                "SELECT user_id FROM users WHERE lower(email) = ?",
                (normalized_email,),
            ).fetchone()
            if existing is not None:
                return
            conn.execute(
                "INSERT INTO users (user_id, email, full_name, role, "
                "factory_name, password_salt, password_hash, wallet_cents, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    spec.user_id,
                    normalized_email,
                    spec.full_name,
                    spec.role,
                    spec.factory_name,
                    spec.salt,
                    spec.digest,
                    spec.wallet_cents,
                    int(time.time()),
                ),
            )

    def debit_user_wallet(self, user_id: str, amount_cents: int) -> int:
        """Atomically deduct wallet funds and return remaining balance."""
        if amount_cents <= 0:
            raise ValidationError("Debit amount must be strictly positive.")
        with self._connection(write=True) as conn:
            row = conn.execute(
                "SELECT wallet_cents FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if row is None:
                raise ResourceNotFoundError("User not found.")
            current = int(row["wallet_cents"])
            if current < amount_cents:
                raise PaymentGatewayError("Insufficient wallet balance.")
            remaining = current - amount_cents
            conn.execute(
                "UPDATE users SET wallet_cents = ? WHERE user_id = ?",
                (remaining, user_id),
            )
        return remaining

    def upsert_category(
        self,
        slug: str,
        name: str,
        parent_slug: str | None,
        display_order: int,
    ) -> None:
        """Insert or update a category record idempotently."""
        with self._connection(write=True) as conn:
            conn.execute(
                "INSERT INTO categories (slug, name, parent_slug, "
                "display_order) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(slug) DO UPDATE SET name = excluded.name, "
                "parent_slug = excluded.parent_slug, "
                "display_order = excluded.display_order",
                (slug, name, parent_slug, display_order),
            )

    def list_categories(self) -> list[dict[str, Any]]:
        """Return all category rows ordered by display_order."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT slug, name, parent_slug, display_order "
                "FROM categories ORDER BY display_order ASC, slug ASC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_category_tree(self) -> list[dict[str, Any]]:
        """Build nested CategoryNode tree populated with product SKUs."""
        categories = self.list_categories()
        with self._connection() as conn:
            prod_rows = conn.execute(
                "SELECT sku, category_slug FROM products ORDER BY sku ASC"
            ).fetchall()

        nodes: dict[str, CategoryNode] = {}
        for cat in categories:
            nodes[str(cat["slug"])] = CategoryNode(
                slug=str(cat["slug"]),
                name=str(cat["name"]),
            )
        for prow in prod_rows:
            cat_slug = str(prow["category_slug"])
            if cat_slug in nodes:
                nodes[cat_slug].add_sku(str(prow["sku"]))

        roots: list[CategoryNode] = []
        for cat in categories:
            slug = str(cat["slug"])
            parent = cat["parent_slug"]
            if parent and str(parent) in nodes:
                nodes[str(parent)].add_child(nodes[slug])
            else:
                roots.append(nodes[slug])
        return [root.to_dict() for root in roots]

    @staticmethod
    def _build_domain_product(row: sqlite3.Row) -> Product:
        variants_raw = json.loads(str(row["variants_json"]))
        variants = tuple(str(v) for v in variants_raw) or ("Standard",)
        spec = ProductSpec(
            sku=str(row["sku"]),
            title=str(row["title"]),
            description=str(row["description"]),
            category_path=str(row["category_slug"]),
            manufacturer=str(row["manufacturer"]),
            base_price=Money(int(row["base_cents"])),
            original_price=Money(int(row["original_cents"])),
            stock=int(row["stock"]),
            rating=float(row["rating"]),
            sold_count=int(row["sold_count"]),
            variants=variants,
            image_path=str(row["image_path"]),
        )
        if bool(row["is_flash_deal"]) and float(row["flash_discount_pct"]) > 0:
            deal = FlashDealSpec(
                flash_discount_pct=float(row["flash_discount_pct"]),
                expires_epoch=int(row["expires_epoch"]),
            )
            return FlashDealProduct(spec, deal)
        return Product(spec)

    @classmethod
    def _serialize_product_row(cls, row: sqlite3.Row) -> dict[str, Any]:
        domain_prod = cls._build_domain_product(row)
        effective_cents = domain_prod.effective_price().cents
        is_flash = isinstance(domain_prod, FlashDealProduct) and (
            domain_prod.is_active()
        )
        return {
            "sku": domain_prod.sku,
            "title": domain_prod.title,
            "description": domain_prod.description,
            "category_slug": domain_prod.category_path,
            "manufacturer": domain_prod.manufacturer,
            "original_cents": domain_prod.original_price.cents,
            "base_cents": domain_prod.base_price.cents,
            "effective_cents": effective_cents,
            "discount_percent": domain_prod.discount_percent(),
            "is_flash_deal": is_flash,
            "flash_discount_pct": float(row["flash_discount_pct"]),
            "expires_epoch": int(row["expires_epoch"]),
            "stock": domain_prod.stock,
            "rating": round(domain_prod.rating, 2),
            "sold_count": domain_prod.sold_count,
            "variants": list(domain_prod.variants),
            "image_path": domain_prod.image_path,
        }

    @classmethod
    def _row_to_snapshot(cls, row: sqlite3.Row) -> ProductSnapshot:
        domain_prod = cls._build_domain_product(row)
        is_flash = isinstance(domain_prod, FlashDealProduct) and (
            domain_prod.is_active()
        )
        return ProductSnapshot(
            sku=domain_prod.sku,
            title=domain_prod.title,
            category=domain_prod.category_path,
            manufacturer=domain_prod.manufacturer,
            original_cents=domain_prod.original_price.cents,
            base_cents=domain_prod.base_price.cents,
            effective_cents=domain_prod.effective_price().cents,
            is_flash_deal=is_flash,
            rating=round(domain_prod.rating, 2),
            sold_count=domain_prod.sold_count,
            stock=domain_prod.stock,
            image_path=domain_prod.image_path,
        )

    def count_products(self) -> int:
        """Return total number of products in the catalog."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM products"
            ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def upsert_product_seed(self, spec: ProductRecordSpec) -> None:
        """Insert seed product if SKU does not already exist."""
        with self._connection(write=True) as conn:
            existing = conn.execute(
                "SELECT sku FROM products WHERE sku = ?",
                (spec.sku,),
            ).fetchone()
            if existing is not None:
                return
            conn.execute(
                "INSERT INTO products (sku, title, description, "
                "category_slug, manufacturer, original_cents, base_cents, "
                "is_flash_deal, flash_discount_pct, expires_epoch, stock, "
                "rating, sold_count, variants_json, image_path, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    spec.sku,
                    spec.title,
                    spec.description,
                    spec.category_slug,
                    spec.manufacturer,
                    spec.original_cents,
                    spec.base_cents,
                    1 if spec.is_flash_deal else 0,
                    spec.flash_discount_pct,
                    spec.expires_epoch,
                    spec.stock,
                    spec.rating,
                    spec.sold_count,
                    json.dumps(list(spec.variants)),
                    spec.image_path,
                    int(time.time()),
                ),
            )

    def create_product(self, spec: ProductRecordSpec) -> dict[str, Any]:
        """Validate via Lab 3 domain models and insert a new product."""
        self._validate_product_spec(spec)
        with self._connection(write=True) as conn:
            existing = conn.execute(
                "SELECT sku FROM products WHERE sku = ?",
                (spec.sku,),
            ).fetchone()
            if existing is not None:
                raise ValidationError(
                    f"Product SKU '{spec.sku}' already exists."
                )
            conn.execute(
                "INSERT INTO products (sku, title, description, "
                "category_slug, manufacturer, original_cents, base_cents, "
                "is_flash_deal, flash_discount_pct, expires_epoch, stock, "
                "rating, sold_count, variants_json, image_path, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    spec.sku,
                    spec.title,
                    spec.description,
                    spec.category_slug,
                    spec.manufacturer,
                    spec.original_cents,
                    spec.base_cents,
                    1 if spec.is_flash_deal else 0,
                    spec.flash_discount_pct,
                    spec.expires_epoch,
                    spec.stock,
                    spec.rating,
                    spec.sold_count,
                    json.dumps(list(spec.variants)),
                    spec.image_path,
                    int(time.time()),
                ),
            )
            row = conn.execute(
                "SELECT * FROM products WHERE sku = ?",
                (spec.sku,),
            ).fetchone()
        if row is None:
            raise ResourceNotFoundError("Product creation failed.")
        return self._serialize_product_row(row)

    @staticmethod
    def _validate_product_spec(spec: ProductRecordSpec) -> None:
        try:
            domain_spec = ProductSpec(
                sku=spec.sku,
                title=spec.title,
                description=spec.description,
                category_path=spec.category_slug,
                manufacturer=spec.manufacturer,
                base_price=Money(spec.base_cents),
                original_price=Money(spec.original_cents),
                stock=spec.stock,
                rating=spec.rating,
                sold_count=spec.sold_count,
                variants=spec.variants,
                image_path=spec.image_path,
            )
            if spec.is_flash_deal:
                FlashDealProduct(
                    domain_spec,
                    FlashDealSpec(
                        flash_discount_pct=spec.flash_discount_pct,
                        expires_epoch=spec.expires_epoch,
                    ),
                )
            else:
                Product(domain_spec)
        except (ValueError, TypeError) as exc:
            raise ValidationError(str(exc)) from exc

    def update_product(
        self, sku: str, updates: dict[str, Any]
    ) -> dict[str, Any]:
        """Update mutable product fields and return updated product dict."""
        with self._connection(write=True) as conn:
            row = conn.execute(
                "SELECT * FROM products WHERE sku = ?",
                (sku,),
            ).fetchone()
            if row is None:
                raise ResourceNotFoundError(f"Product '{sku}' not found.")
            merged = self._merge_product_updates(row, updates)
            self._validate_product_spec(merged)
            conn.execute(
                "UPDATE products SET title = ?, description = ?, "
                "category_slug = ?, manufacturer = ?, original_cents = ?, "
                "base_cents = ?, is_flash_deal = ?, flash_discount_pct = ?, "
                "expires_epoch = ?, stock = ?, variants_json = ?, "
                "image_path = ? WHERE sku = ?",
                (
                    merged.title,
                    merged.description,
                    merged.category_slug,
                    merged.manufacturer,
                    merged.original_cents,
                    merged.base_cents,
                    1 if merged.is_flash_deal else 0,
                    merged.flash_discount_pct,
                    merged.expires_epoch,
                    merged.stock,
                    json.dumps(list(merged.variants)),
                    merged.image_path,
                    sku,
                ),
            )
            updated_row = conn.execute(
                "SELECT * FROM products WHERE sku = ?",
                (sku,),
            ).fetchone()
        if updated_row is None:
            raise ResourceNotFoundError(f"Product '{sku}' not found.")
        return self._serialize_product_row(updated_row)

    @staticmethod
    def _merge_product_updates(
        row: sqlite3.Row, updates: dict[str, Any]
    ) -> ProductRecordSpec:
        variants_data = updates.get("variants")
        if variants_data is not None:
            variants = tuple(str(v) for v in variants_data) or ("Standard",)
        else:
            variants = tuple(
                str(v) for v in json.loads(str(row["variants_json"]))
            )
        return ProductRecordSpec(
            sku=str(row["sku"]),
            title=str(updates.get("title", row["title"])),
            description=str(updates.get("description", row["description"])),
            category_slug=str(
                updates.get("category_slug", row["category_slug"])
            ),
            manufacturer=str(
                updates.get("manufacturer", row["manufacturer"])
            ),
            original_cents=int(
                updates.get("original_cents", row["original_cents"])
            ),
            base_cents=int(updates.get("base_cents", row["base_cents"])),
            is_flash_deal=bool(
                updates.get("is_flash_deal", bool(row["is_flash_deal"]))
            ),
            flash_discount_pct=float(
                updates.get("flash_discount_pct", row["flash_discount_pct"])
            ),
            expires_epoch=int(
                updates.get("expires_epoch", row["expires_epoch"])
            ),
            stock=int(updates.get("stock", row["stock"])),
            rating=float(row["rating"]),
            sold_count=int(row["sold_count"]),
            variants=variants,
            image_path=str(updates.get("image_path", row["image_path"])),
        )

    def delete_product(self, sku: str) -> None:
        """Delete a product by SKU or raise ResourceNotFoundError."""
        with self._connection(write=True) as conn:
            cursor = conn.execute(
                "DELETE FROM products WHERE sku = ?",
                (sku,),
            )
            if cursor.rowcount == 0:
                raise ResourceNotFoundError(f"Product '{sku}' not found.")

    def get_product(self, sku: str) -> dict[str, Any] | None:
        """Fetch and serialize a single product by SKU."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM products WHERE sku = ?",
                (sku,),
            ).fetchone()
        return self._serialize_product_row(row) if row is not None else None

    def list_products(self) -> list[dict[str, Any]]:
        """Return all serialized catalog products."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM products ORDER BY sold_count DESC, sku ASC"
            ).fetchall()
        return [self._serialize_product_row(row) for row in rows]

    def list_product_snapshots(self) -> tuple[ProductSnapshot, ...]:
        """Return immutable ProductSnapshot tuple for Lab 4/Lab 7 pipelines."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM products ORDER BY sold_count DESC, sku ASC"
            ).fetchall()
        return tuple(self._row_to_snapshot(row) for row in rows)

    def list_reviews(self, sku: str) -> list[dict[str, Any]]:
        """Return reviews for a product ordered newest first."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT id, sku, user_email, author_name, rating, comment, "
                "created_at FROM reviews WHERE sku = ? "
                "ORDER BY created_at DESC, id DESC",
                (sku,),
            ).fetchall()
        return [dict(row) for row in rows]

    def count_reviews(self) -> int:
        """Return total number of stored reviews."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM reviews"
            ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def add_review(
        self, spec: ReviewCreateSpec
    ) -> tuple[dict[str, Any], float]:
        """Insert a review, update rating matrix, and recompute average."""
        if spec.rating < 1 or spec.rating > 5:
            raise ValidationError("Rating must be between 1 and 5.")
        if not spec.comment.strip():
            raise ValidationError("Review comment must be non-empty.")

        now = int(time.time())
        with self._connection(write=True) as conn:
            prod = conn.execute(
                "SELECT sku FROM products WHERE sku = ?",
                (spec.sku,),
            ).fetchone()
            if prod is None:
                raise ResourceNotFoundError(
                    f"Product '{spec.sku}' not found."
                )
            cursor = conn.execute(
                "INSERT INTO reviews (sku, user_email, author_name, rating, "
                "comment, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    spec.sku,
                    spec.user_email,
                    spec.author_name,
                    spec.rating,
                    spec.comment.strip(),
                    now,
                ),
            )
            conn.execute(
                "INSERT INTO user_product_ratings (user_id, sku, rating) "
                "VALUES (?, ?, ?) ON CONFLICT(user_id, sku) "
                "DO UPDATE SET rating = excluded.rating",
                (spec.user_id, spec.sku, float(spec.rating)),
            )
            avg_row = conn.execute(
                "SELECT AVG(rating) AS avg_rating FROM reviews WHERE sku = ?",
                (spec.sku,),
            ).fetchone()
            new_rating = round(float(avg_row["avg_rating"]), 2)
            conn.execute(
                "UPDATE products SET rating = ? WHERE sku = ?",
                (new_rating, spec.sku),
            )
            review_row = conn.execute(
                "SELECT id, sku, user_email, author_name, rating, comment, "
                "created_at FROM reviews WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return dict(review_row), new_rating

    def upsert_user_rating(
        self, user_id: str, sku: str, rating: float
    ) -> None:
        """Insert or update a rating entry in user_product_ratings."""
        with self._connection(write=True) as conn:
            conn.execute(
                "INSERT INTO user_product_ratings (user_id, sku, rating) "
                "VALUES (?, ?, ?) ON CONFLICT(user_id, sku) "
                "DO UPDATE SET rating = excluded.rating",
                (user_id, sku, rating),
            )

    def list_all_ratings(self) -> list[tuple[str, str, float]]:
        """Return all (user_id, sku, rating) tuples for SparseMatrix."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT user_id, sku, rating FROM user_product_ratings "
                "ORDER BY user_id ASC, sku ASC"
            ).fetchall()
        return [
            (str(r["user_id"]), str(r["sku"]), float(r["rating"]))
            for r in rows
        ]

    def get_wishlist_skus(self, user_id: str) -> list[str]:
        """Return ordered list of SKUs in user's wishlist."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT sku FROM wishlists WHERE user_id = ? "
                "ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
        return [str(r["sku"]) for r in rows]

    def add_wishlist(self, user_id: str, sku: str) -> list[str]:
        """Add SKU to user's wishlist and return updated SKU list."""
        with self._connection(write=True) as conn:
            prod = conn.execute(
                "SELECT sku FROM products WHERE sku = ?",
                (sku,),
            ).fetchone()
            if prod is None:
                raise ResourceNotFoundError(f"Product '{sku}' not found.")
            conn.execute(
                "INSERT OR IGNORE INTO wishlists (user_id, sku, created_at) "
                "VALUES (?, ?, ?)",
                (user_id, sku, int(time.time())),
            )
        return self.get_wishlist_skus(user_id)

    def remove_wishlist(self, user_id: str, sku: str) -> list[str]:
        """Remove SKU from user's wishlist and return updated SKU list."""
        with self._connection(write=True) as conn:
            conn.execute(
                "DELETE FROM wishlists WHERE user_id = ? AND sku = ?",
                (user_id, sku),
            )
        return self.get_wishlist_skus(user_id)

    def upsert_coupon(self, spec: CouponRecordSpec) -> None:
        """Insert or update a promotional coupon definition."""
        with self._connection(write=True) as conn:
            conn.execute(
                "INSERT INTO coupons (code, discount_type, value, "
                "min_spend_cents, label, weight) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(code) DO UPDATE SET "
                "discount_type = excluded.discount_type, "
                "value = excluded.value, "
                "min_spend_cents = excluded.min_spend_cents, "
                "label = excluded.label, weight = excluded.weight",
                (
                    spec.code.upper(),
                    spec.discount_type,
                    spec.value,
                    spec.min_spend_cents,
                    spec.label,
                    spec.weight,
                ),
            )

    def list_coupons(self) -> list[dict[str, Any]]:
        """Return all wheel/vault coupon definitions."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT code, discount_type, value, min_spend_cents, "
                "label, weight FROM coupons ORDER BY rowid ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_coupon(self, code: str) -> CouponRule | None:
        """Return a Lab 4 CouponRule by code, or None if missing."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT code, discount_type, value, min_spend_cents, label "
                "FROM coupons WHERE upper(code) = ?",
                (code.strip().upper(),),
            ).fetchone()
        if row is None:
            return None
        return CouponRule(
            code=str(row["code"]),
            discount_type=str(row["discount_type"]),
            value=int(row["value"]),
            min_spend_cents=int(row["min_spend_cents"]),
            label=str(row["label"]),
        )

    def list_user_coupons(self, user_id: str) -> list[dict[str, Any]]:
        """Return coupons won by a user joined with coupon metadata."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT uc.id, uc.code, uc.acquired_at, uc.used, "
                "c.discount_type, c.value, c.min_spend_cents, c.label "
                "FROM user_coupons uc "
                "JOIN coupons c ON uc.code = c.code "
                "WHERE uc.user_id = ? ORDER BY uc.id DESC",
                (user_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def grant_user_coupon(self, user_id: str, code: str) -> None:
        """Record a spun/won coupon in the user's coupon vault."""
        with self._connection(write=True) as conn:
            conn.execute(
                "INSERT INTO user_coupons (user_id, code, acquired_at, used) "
                "VALUES (?, ?, ?, 0)",
                (user_id, code.upper(), int(time.time())),
            )

    def place_order_atomic(self, spec: OrderPersistSpec) -> dict[str, Any]:
        """Atomically verify stock, debit wallet if needed, and save order."""
        now = int(time.time())
        with self._connection(write=True) as conn:
            for line in spec.lines:
                prod = conn.execute(
                    "SELECT stock FROM products WHERE sku = ?",
                    (line.sku,),
                ).fetchone()
                if prod is None:
                    raise ResourceNotFoundError(
                        f"Product '{line.sku}' not found."
                    )
                if int(prod["stock"]) < line.quantity:
                    raise OutOfStockError(
                        f"Insufficient stock for '{line.sku}'."
                    )

            if spec.payment_method == "wallet":
                user_row = conn.execute(
                    "SELECT wallet_cents FROM users WHERE user_id = ?",
                    (spec.user_id,),
                ).fetchone()
                if user_row is None:
                    raise ResourceNotFoundError("User not found.")
                current_wallet = int(user_row["wallet_cents"])
                if current_wallet < spec.total_cents:
                    raise PaymentGatewayError("Insufficient wallet balance.")
                conn.execute(
                    "UPDATE users SET wallet_cents = ? WHERE user_id = ?",
                    (current_wallet - spec.total_cents, spec.user_id),
                )

            for line in spec.lines:
                conn.execute(
                    "UPDATE products SET stock = stock - ?, "
                    "sold_count = sold_count + ? WHERE sku = ?",
                    (line.quantity, line.quantity, line.sku),
                )

            if spec.coupon_code:
                conn.execute(
                    "UPDATE user_coupons SET used = 1 "
                    "WHERE id = (SELECT id FROM user_coupons "
                    "WHERE user_id = ? AND code = ? AND used = 0 "
                    "ORDER BY id ASC LIMIT 1)",
                    (spec.user_id, spec.coupon_code),
                )

            conn.execute(
                "INSERT INTO orders (order_id, user_id, status, "
                "payment_method, payment_ref, shipping_address_json, "
                "coupon_code, subtotal_cents, discount_cents, "
                "shipping_cents, total_cents, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    spec.order_id,
                    spec.user_id,
                    spec.status,
                    spec.payment_method,
                    spec.payment_ref,
                    json.dumps(spec.shipping_address),
                    spec.coupon_code,
                    spec.subtotal_cents,
                    spec.discount_cents,
                    spec.shipping_cents,
                    spec.total_cents,
                    now,
                ),
            )

            for line in spec.lines:
                conn.execute(
                    "INSERT INTO order_items (order_id, sku, title, variant, "
                    "unit_cents, quantity) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        spec.order_id,
                        line.sku,
                        line.title,
                        line.variant,
                        line.unit_cents,
                        line.quantity,
                    ),
                )

        order = self.get_order(spec.order_id)
        if order is None:
            raise ValidationError("Failed to retrieve persisted order.")
        return order

    def _hydrate_order_row(
        self, conn: sqlite3.Connection, row: sqlite3.Row
    ) -> dict[str, Any]:
        items_rows = conn.execute(
            "SELECT sku, title, variant, unit_cents, quantity "
            "FROM order_items WHERE order_id = ? ORDER BY id ASC",
            (str(row["order_id"]),),
        ).fetchall()
        return {
            "order_id": str(row["order_id"]),
            "user_id": str(row["user_id"]),
            "status": str(row["status"]),
            "payment_method": str(row["payment_method"]),
            "payment_ref": str(row["payment_ref"]),
            "shipping_address": json.loads(str(row["shipping_address_json"])),
            "coupon_code": row["coupon_code"],
            "subtotal_cents": int(row["subtotal_cents"]),
            "discount_cents": int(row["discount_cents"]),
            "shipping_cents": int(row["shipping_cents"]),
            "total_cents": int(row["total_cents"]),
            "created_at": int(row["created_at"]),
            "items": [dict(item) for item in items_rows],
        }

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        """Fetch an order with its composed order_items."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM orders WHERE order_id = ?",
                (order_id,),
            ).fetchone()
            if row is None:
                return None
            return self._hydrate_order_row(conn, row)

    def list_orders_for_user(self, user_id: str) -> list[dict[str, Any]]:
        """Return orders owned by ``user_id`` ordered newest first."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM orders WHERE user_id = ? "
                "ORDER BY created_at DESC, rowid DESC",
                (user_id,),
            ).fetchall()
            return [self._hydrate_order_row(conn, row) for row in rows]

    def list_all_orders(self) -> list[dict[str, Any]]:
        """Return all platform orders for admin inspection."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM orders ORDER BY created_at DESC, rowid DESC"
            ).fetchall()
            return [self._hydrate_order_row(conn, row) for row in rows]

    def advance_order_status(self, order_id: str) -> str | None:
        """Advance an order to its next lifecycle status if not terminal."""
        with self._connection(write=True) as conn:
            row = conn.execute(
                "SELECT status FROM orders WHERE order_id = ?",
                (order_id,),
            ).fetchone()
            if row is None:
                return None
            current = str(row["status"])
            if current not in ORDER_STATUSES:
                return None
            idx = ORDER_STATUSES.index(current)
            if idx >= len(ORDER_STATUSES) - 1:
                return None
            next_status = ORDER_STATUSES[idx + 1]
            conn.execute(
                "UPDATE orders SET status = ? WHERE order_id = ?",
                (next_status, order_id),
            )
            return next_status
