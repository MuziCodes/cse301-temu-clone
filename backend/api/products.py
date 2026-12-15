"""Catalog browsing, categories, reviews, and SparseMatrix recommendations."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    AppContainer,
    build_rating_sparse_matrix,
    get_container,
    get_current_user,
    get_optional_user,
)
from backend.api.schemas import ReviewCreateRequest
from backend.db.database import ReviewCreateSpec
from backend.domain.functional_pipeline import (
    filter_and_rank_catalog,
    flatten_category_tree,
)
from backend.resilience.exceptions import ResourceNotFoundError

router = APIRouter(prefix="/api", tags=["catalog"])


@router.get("/products")
def list_products(
    q: str = "",
    category: str = "",
    max_price_cents: int | None = Query(default=None, ge=0),
    flash_only: bool = False,
    sort: str = "best_selling",
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Filter and rank catalog products using Lab 4 functional pipeline."""
    snapshots = container.db.list_product_snapshots()
    ranked = filter_and_rank_catalog(
        snapshots,
        query=q,
        category=category,
        max_price_cents=max_price_cents,
        flash_only=flash_only,
        sort_by=sort,
    )
    by_sku = {item["sku"]: item for item in container.db.list_products()}
    items: list[dict[str, Any]] = []
    for snap in ranked:
        full_item = by_sku.get(snap.sku)
        if full_item is not None:
            items.append(full_item)
        else:
            items.append(asdict(snap))

    return {
        "items": items,
        "total": len(items),
        "applied_filters": {
            "q": q,
            "category": category,
            "max_price_cents": max_price_cents,
            "flash_only": flash_only,
            "sort": sort,
        },
    }


@router.get("/products/{sku}")
def get_product_detail(
    sku: str,
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Fetch single product detail and associated reviews."""
    product = container.db.get_product(sku)
    if product is None:
        raise ResourceNotFoundError(f"Product '{sku}' not found.")
    reviews = container.db.list_reviews(sku)
    return {"product": product, "reviews": reviews}


@router.get("/products/{sku}/reviews")
def get_product_reviews(
    sku: str,
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """List reviews for a product SKU."""
    product = container.db.get_product(sku)
    if product is None:
        raise ResourceNotFoundError(f"Product '{sku}' not found.")
    return {"sku": sku, "reviews": container.db.list_reviews(sku)}


@router.post("/products/{sku}/reviews", status_code=status.HTTP_201_CREATED)
def create_product_review(
    sku: str,
    payload: ReviewCreateRequest,
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Post a verified review and recompute the product's average rating."""
    review, new_rating = container.db.add_review(
        ReviewCreateSpec(
            sku=sku,
            user_id=str(user["user_id"]),
            user_email=str(user["email"]),
            author_name=str(user["full_name"]),
            rating=payload.rating,
            comment=payload.comment,
        )
    )
    return {"review": review, "new_rating": new_rating}


@router.get("/categories/tree")
def get_categories_tree(
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Return nested CategoryNode tree and Lab 4 flattened slug tuple."""
    tree = container.db.get_category_tree()
    flattened = list(flatten_category_tree(tree))
    return {"tree": tree, "flattened": flattened}


@router.get("/recommendations")
def get_recommendations(
    limit: int = Query(default=6, ge=1, le=24),
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Recommend products via Lab 8 SparseMatrix CF with cold-start fallback.
    """
    matrix, user_to_row, skus = build_rating_sparse_matrix(container.db)
    all_products = {p["sku"]: p for p in container.db.list_products()}
    recommended_skus: list[str] = []
    cold_start = True

    if user is not None:
        row_idx = user_to_row.get(str(user["user_id"]))
        if row_idx is not None:
            cf_cols = matrix.recommend_columns_for_row(
                row_idx, top_k=limit
            )
            if cf_cols:
                cold_start = False
                for col_idx, _score in cf_cols:
                    if 0 <= col_idx < len(skus):
                        recommended_skus.append(skus[col_idx])

    if len(recommended_skus) < limit:
        snapshots = container.db.list_product_snapshots()
        fallback = filter_and_rank_catalog(snapshots, sort_by="rating")
        for snap in fallback:
            if snap.sku not in recommended_skus:
                recommended_skus.append(snap.sku)
            if len(recommended_skus) >= limit:
                break

    items = [
        all_products[sku]
        for sku in recommended_skus[:limit]
        if sku in all_products
    ]
    return {
        "items": items,
        "matrix_stats": {
            "rows": matrix.rows,
            "cols": matrix.cols,
            "non_zero_count": matrix.non_zero_count(),
            "density": round(matrix.density(), 6),
            "cold_start": cold_start,
        },
    }
