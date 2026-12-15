"""Pure functional pricing, catalog filtering, and streaming pipeline (Lab 4).

This module provides immutable DTOs, higher-order predicate builders,
function composition, map/filter/reduce catalog and checkout pipelines,
recursive category-tree flattening, and a lazy lightning-deal generator.
Zero input mutation and zero global mutable state are permitted.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import reduce
import operator
from typing import Any


@dataclass(frozen=True)
class ProductSnapshot:
    """Immutable projection of a catalog product for functional pipelines."""

    sku: str
    title: str
    category: str
    manufacturer: str
    original_cents: int
    base_cents: int
    effective_cents: int
    is_flash_deal: bool
    rating: float
    sold_count: int
    stock: int
    image_path: str


@dataclass(frozen=True)
class CouponRule:
    """Immutable promotional coupon rule definition."""

    code: str
    discount_type: str
    value: int
    min_spend_cents: int
    label: str


@dataclass(frozen=True)
class SquadTierRule:
    """Immutable wholesale discount tier unlocked at a buyer headcount."""

    min_members: int
    discount_pct: int
    label: str


DEFAULT_SQUAD_TIERS: tuple[SquadTierRule, ...] = (
    SquadTierRule(min_members=3, discount_pct=15, label="Bronze Squad"),
    SquadTierRule(min_members=5, discount_pct=25, label="Silver Squad"),
    SquadTierRule(
        min_members=10,
        discount_pct=40,
        label="Factory Wholesale",
    ),
)


@dataclass(frozen=True)
class CartLineSnapshot:
    """Immutable snapshot of a single shopping-cart line item."""

    sku: str
    title: str
    original_cents: int
    unit_cents: int
    quantity: int
    squad_savings_cents: int = 0


@dataclass(frozen=True)
class PricingSummary:
    """Immutable checkout pricing breakdown produced by the pipeline."""

    original_cents: int
    subtotal_cents: int
    flash_savings_cents: int
    coupon_discount_cents: int
    shipping_cents: int
    final_total_cents: int
    applied_coupon: str | None
    squad_savings_cents: int = 0


def compose(*funcs: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Compose functions right-to-left: compose(f, g)(x) == f(g(x))."""

    def _composed(value: Any) -> Any:
        return reduce(lambda acc, func: func(acc), reversed(funcs), value)

    return _composed


def build_price_filter(
    min_cents: int,
    max_cents: int | None,
) -> Callable[[ProductSnapshot], bool]:
    """Build a predicate matching products within an inclusive price range."""

    def _matches(product: ProductSnapshot) -> bool:
        if product.effective_cents < min_cents:
            return False
        if max_cents is not None and product.effective_cents > max_cents:
            return False
        return True

    return _matches


def build_category_filter(category: str) -> Callable[[ProductSnapshot], bool]:
    """Build a case-insensitive predicate matching a category slug."""
    normalized = category.strip().lower()
    if not normalized or normalized == "all":
        return lambda _product: True

    def _matches(product: ProductSnapshot) -> bool:
        product_cat = product.category.strip().lower()
        return (
            product_cat == normalized
            or product_cat.startswith(f"{normalized}/")
        )

    return _matches


def build_query_filter(query: str) -> Callable[[ProductSnapshot], bool]:
    """Build a case-insensitive substring predicate over product metadata."""
    normalized = query.strip().lower()
    if not normalized:
        return lambda _product: True

    def _matches(product: ProductSnapshot) -> bool:
        searchable = (
            product.title,
            product.sku,
            product.category,
            product.manufacturer,
        )
        return any(normalized in field.lower() for field in searchable)

    return _matches


def _sort_key_for_mode(
    sort_by: str,
) -> Callable[[ProductSnapshot], tuple[Any, ...]]:
    """Return a pure sorting key function for a requested ranking mode."""
    mode = sort_by.strip().lower()
    if mode == "price_asc":
        return lambda p: (p.effective_cents, -p.sold_count, p.sku)
    if mode == "price_desc":
        return lambda p: (-p.effective_cents, -p.sold_count, p.sku)
    if mode in ("rating", "top_rated"):
        return lambda p: (-p.rating, -p.sold_count, p.sku)
    if mode == "discount":
        return lambda p: (
            -(
                (p.original_cents - p.effective_cents)
                / max(p.original_cents, 1)
            ),
            -p.sold_count,
            p.sku,
        )
    return lambda p: (-p.sold_count, -p.rating, p.sku)


def filter_and_rank_catalog(
    items: Sequence[ProductSnapshot],
    query: str = "",
    category: str = "",
    max_price_cents: int | None = None,
    flash_only: bool = False,
    sort_by: str = "best_selling",
) -> tuple[ProductSnapshot, ...]:
    """Purely filter and sort product snapshots into a new tuple."""
    query_pred = build_query_filter(query)
    category_pred = build_category_filter(category)
    price_pred = build_price_filter(0, max_price_cents)
    flash_pred: Callable[[ProductSnapshot], bool] = (
        (lambda p: p.is_flash_deal) if flash_only else (lambda _p: True)
    )

    def _combined_pred(product: ProductSnapshot) -> bool:
        return (
            query_pred(product)
            and category_pred(product)
            and price_pred(product)
            and flash_pred(product)
        )

    filtered = filter(_combined_pred, items)
    ranked = sorted(filtered, key=_sort_key_for_mode(sort_by))
    return tuple(ranked)


def _evaluate_coupon(
    subtotal_cents: int,
    coupon: CouponRule | None,
) -> tuple[int, bool, str | None]:
    """Return (discount_cents, free_shipping_granted, applied_code)."""
    if coupon is None or subtotal_cents <= 0:
        return (0, False, None)
    if subtotal_cents < coupon.min_spend_cents:
        return (0, False, None)

    kind = coupon.discount_type.strip().lower()
    if kind == "percent":
        pct = max(0, min(100, coupon.value))
        discount = min(subtotal_cents, round(subtotal_cents * pct / 100))
        return (discount, False, coupon.code)
    if kind == "fixed":
        discount = min(subtotal_cents, max(0, coupon.value))
        return (discount, False, coupon.code)
    if kind == "free_shipping":
        return (0, True, coupon.code)
    return (0, False, None)


def compute_checkout_summary(
    lines: Sequence[CartLineSnapshot],
    coupon: CouponRule | None = None,
    free_shipping_threshold_cents: int = 2500,
    standard_shipping_cents: int = 399,
) -> PricingSummary:
    """Compute immutable checkout pricing via pure map/reduce aggregation."""
    original_cents = reduce(
        operator.add,
        map(
            lambda line: max(0, line.original_cents) * max(0, line.quantity),
            lines,
        ),
        0,
    )
    subtotal_cents = reduce(
        operator.add,
        map(
            lambda line: max(0, line.unit_cents) * max(0, line.quantity),
            lines,
        ),
        0,
    )
    squad_savings_cents = reduce(
        operator.add,
        map(
            lambda line: max(0, line.squad_savings_cents)
            * max(0, line.quantity),
            lines,
        ),
        0,
    )
    flash_savings_cents = max(
        0, original_cents - subtotal_cents - squad_savings_cents
    )

    coupon_discount_cents, coupon_free_shipping, applied_coupon = (
        _evaluate_coupon(subtotal_cents, coupon)
    )
    discounted_subtotal = max(0, subtotal_cents - coupon_discount_cents)

    if subtotal_cents == 0 or coupon_free_shipping:
        shipping_cents = 0
    elif subtotal_cents >= free_shipping_threshold_cents:
        shipping_cents = 0
    else:
        shipping_cents = max(0, standard_shipping_cents)

    final_total_cents = discounted_subtotal + shipping_cents
    return PricingSummary(
        original_cents=original_cents,
        subtotal_cents=subtotal_cents,
        flash_savings_cents=flash_savings_cents,
        coupon_discount_cents=coupon_discount_cents,
        shipping_cents=shipping_cents,
        final_total_cents=final_total_cents,
        applied_coupon=applied_coupon,
        squad_savings_cents=squad_savings_cents,
    )


def evaluate_squad_tier(
    member_count: int,
    tiers: Sequence[SquadTierRule] = DEFAULT_SQUAD_TIERS,
) -> tuple[int, str | None, SquadTierRule | None]:
    """Purely compute unlocked discount %, tier label, and next milestone."""
    safe_count = max(0, member_count)
    ordered = tuple(sorted(tiers, key=lambda tier: tier.min_members))
    unlocked = tuple(
        filter(lambda tier: safe_count >= tier.min_members, ordered)
    )
    upcoming = tuple(
        filter(lambda tier: safe_count < tier.min_members, ordered)
    )
    best_tier = (
        reduce(
            lambda best, cur: (
                cur if cur.discount_pct >= best.discount_pct else best
            ),
            unlocked,
        )
        if unlocked
        else None
    )
    next_tier = upcoming[0] if upcoming else None
    if best_tier is None:
        return (0, None, next_tier)
    return (best_tier.discount_pct, best_tier.label, next_tier)


def apply_squad_discount_cents(base_cents: int, discount_pct: int) -> int:
    """Pure integer-cent wholesale price after applying a squad tier %."""
    clamped_base = max(1, base_cents)
    clamped_pct = max(0, min(90, discount_pct))
    discount = round(clamped_base * clamped_pct / 100)
    return max(1, clamped_base - discount)


def flatten_category_tree(
    tree: Mapping[str, Any] | Sequence[Mapping[str, Any]],
) -> tuple[str, ...]:
    """Recursively flatten nested category dicts into ordered slug tuples."""
    if isinstance(tree, Mapping):
        slug = str(tree.get("slug", "")).strip()
        raw_children = tree.get("children", ())
        child_slugs: tuple[str, ...] = (
            flatten_category_tree(raw_children) if raw_children else ()
        )
        prefix: tuple[str, ...] = (slug,) if slug else ()
        return prefix + child_slugs

    if not tree:
        return ()
    return flatten_category_tree(tree[0]) + flatten_category_tree(tree[1:])


def stream_lightning_deals(
    products: Iterable[ProductSnapshot],
    batch_size: int = 6,
) -> Iterator[tuple[ProductSnapshot, ...]]:
    """Lazily yield batches of flash-deal ProductSnapshots."""
    if batch_size <= 0:
        raise ValueError("batch_size must be a positive integer.")

    def _generator() -> Iterator[tuple[ProductSnapshot, ...]]:
        batch: list[ProductSnapshot] = []
        for product in filter(lambda item: item.is_flash_deal, products):
            batch.append(product)
            if len(batch) == batch_size:
                yield tuple(batch)
                batch = []
        if batch:
            yield tuple(batch)

    return _generator()
