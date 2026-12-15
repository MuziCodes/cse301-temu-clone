"""Black-box acceptance tests for Track B Functional Pipeline (Lab 4)."""

from dataclasses import FrozenInstanceError
import inspect
import unittest

from backend.domain.functional_pipeline import (
    CartLineSnapshot,
    CouponRule,
    PricingSummary,
    ProductSnapshot,
    build_category_filter,
    build_price_filter,
    build_query_filter,
    compose,
    compute_checkout_summary,
    filter_and_rank_catalog,
    flatten_category_tree,
    stream_lightning_deals,
)


def _sample_products() -> list[ProductSnapshot]:
    """Return a sample catalog list for purity and pipeline tests."""
    return [
        ProductSnapshot(
            sku="SKU-1",
            title="USB-C Fast Charger",
            category="electronics",
            manufacturer="Shenzhen Power",
            original_cents=2500,
            base_cents=1500,
            effective_cents=1200,
            is_flash_deal=True,
            rating=4.9,
            sold_count=420,
            stock=50,
            image_path="/assets/products/electronics.svg",
        ),
        ProductSnapshot(
            sku="SKU-2",
            title="Silicone Kitchen Mat",
            category="home-kitchen",
            manufacturer="Ningbo Home",
            original_cents=1200,
            base_cents=800,
            effective_cents=800,
            is_flash_deal=False,
            rating=4.5,
            sold_count=180,
            stock=40,
            image_path="/assets/products/home-kitchen.svg",
        ),
        ProductSnapshot(
            sku="SKU-3",
            title="Bluetooth Mechanical Keyboard",
            category="electronics",
            manufacturer="Dongguan Tech",
            original_cents=6000,
            base_cents=4000,
            effective_cents=3200,
            is_flash_deal=True,
            rating=4.8,
            sold_count=650,
            stock=25,
            image_path="/assets/products/electronics.svg",
        ),
    ]


class TestImmutableDTOs(unittest.TestCase):
    """Frozen dataclass immutability checks."""

    def test_frozen_dtos_raise_on_mutation(self) -> None:
        prod = _sample_products()[0]
        coupon = CouponRule("TEMU10", "percent", 10, 1000, "10% off")
        line = CartLineSnapshot("SKU-1", "Charger", 2500, 1200, 2)
        summary = PricingSummary(5000, 2400, 2600, 240, 399, 2559, "TEMU10")

        with self.assertRaises(FrozenInstanceError):
            prod.effective_cents = 999  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            coupon.value = 50  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            line.quantity = 5  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            summary.final_total_cents = 0  # type: ignore[misc]


class TestHigherOrderAndCatalogPipeline(unittest.TestCase):
    """Tests for compose(), filter builders, and catalog pipeline purity."""

    def test_compose_and_predicates(self) -> None:
        fn = compose(lambda x: x * 2, lambda x: x + 3)
        self.assertEqual(fn(5), 16)

        prods = _sample_products()
        price_fn = build_price_filter(1000, 2000)
        self.assertTrue(price_fn(prods[0]))
        self.assertFalse(price_fn(prods[1]))
        self.assertFalse(price_fn(prods[2]))

        cat_fn = build_category_filter("electronics")
        self.assertTrue(cat_fn(prods[0]))
        self.assertFalse(cat_fn(prods[1]))

        query_fn = build_query_filter("keyboard")
        self.assertFalse(query_fn(prods[0]))
        self.assertTrue(query_fn(prods[2]))

    def test_filter_and_rank_purity_and_modes(self) -> None:
        items = _sample_products()
        snapshot_before = list(items)

        res1 = filter_and_rank_catalog(
            items,
            category="electronics",
            flash_only=True,
            sort_by="best_selling",
        )
        res2 = filter_and_rank_catalog(
            items,
            category="electronics",
            flash_only=True,
            sort_by="best_selling",
        )
        self.assertIsInstance(res1, tuple)
        self.assertEqual(res1, res2)
        self.assertEqual(items, snapshot_before)
        self.assertEqual([p.sku for p in res1], ["SKU-3", "SKU-1"])

        by_price_asc = filter_and_rank_catalog(items, sort_by="price_asc")
        self.assertEqual(
            [p.sku for p in by_price_asc], ["SKU-2", "SKU-1", "SKU-3"]
        )

        by_price_desc = filter_and_rank_catalog(items, sort_by="price_desc")
        self.assertEqual(
            [p.sku for p in by_price_desc], ["SKU-3", "SKU-1", "SKU-2"]
        )

        max_filtered = filter_and_rank_catalog(
            items, query="charger", max_price_cents=1500
        )
        self.assertEqual([p.sku for p in max_filtered], ["SKU-1"])


class TestCheckoutSummaryAndRecursion(unittest.TestCase):
    """Tests for checkout pricing, recursive flatten, and lazy stream."""

    def test_checkout_summary_coupons_and_shipping(self) -> None:
        lines = [
            CartLineSnapshot("SKU-1", "Charger", 2500, 1200, 1),
            CartLineSnapshot("SKU-2", "Mat", 1200, 800, 1),
        ]
        base = compute_checkout_summary(lines)
        self.assertEqual(base.original_cents, 3700)
        self.assertEqual(base.subtotal_cents, 2000)
        self.assertEqual(base.flash_savings_cents, 1700)
        self.assertEqual(base.coupon_discount_cents, 0)
        self.assertEqual(base.shipping_cents, 399)
        self.assertEqual(base.final_total_cents, 2399)
        self.assertIsNone(base.applied_coupon)

        pct_coupon = CouponRule("TEMU10", "percent", 10, 1500, "10% Off")
        with_pct = compute_checkout_summary(lines, coupon=pct_coupon)
        self.assertEqual(with_pct.coupon_discount_cents, 200)
        self.assertEqual(with_pct.applied_coupon, "TEMU10")
        self.assertEqual(with_pct.final_total_cents, 2199)

        high_min = CouponRule("MEGA30", "fixed", 1000, 5000, "$10 Off")
        ignored = compute_checkout_summary(lines, coupon=high_min)
        self.assertEqual(ignored.coupon_discount_cents, 0)
        self.assertIsNone(ignored.applied_coupon)

        free_ship = CouponRule(
            "FREESHIP", "free_shipping", 0, 1000, "Free Ship"
        )
        shipped_free = compute_checkout_summary(lines, coupon=free_ship)
        self.assertEqual(shipped_free.shipping_cents, 0)
        self.assertEqual(shipped_free.final_total_cents, 2000)

        free_over_threshold = compute_checkout_summary(
            [CartLineSnapshot("SKU-3", "Keyboard", 6000, 3200, 1)]
        )
        self.assertEqual(free_over_threshold.shipping_cents, 0)

    def test_flatten_category_tree_recursive(self) -> None:
        tree = [
            {
                "slug": "electronics",
                "name": "Electronics",
                "children": [
                    {"slug": "audio", "name": "Audio", "children": []},
                    {"slug": "cables", "name": "Cables", "children": []},
                ],
            },
            {"slug": "home-kitchen", "name": "Home & Kitchen", "children": []},
        ]
        flattened = flatten_category_tree(tree)
        self.assertIsInstance(flattened, tuple)
        self.assertEqual(
            flattened, ("electronics", "audio", "cables", "home-kitchen")
        )

    def test_stream_lightning_deals_lazy_generator(self) -> None:
        items = _sample_products()
        gen = stream_lightning_deals(items, batch_size=1)
        self.assertTrue(inspect.isgenerator(gen) or hasattr(gen, "__next__"))
        batches = list(gen)
        self.assertEqual(len(batches), 2)
        self.assertIsInstance(batches[0], tuple)
        self.assertEqual(batches[0][0].sku, "SKU-1")
        self.assertEqual(batches[1][0].sku, "SKU-3")


if __name__ == "__main__":
    unittest.main()
