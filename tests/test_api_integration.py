"""Black-box FastAPI & SQLite integration tests (Lab 9 Milestone 3)."""

from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.api.app import create_app


class TestTemuApiIntegration(unittest.TestCase):
    """End-to-end API integration tests against an isolated SQLite DB."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_temu.db"
        self.app = create_app(db_path=self.db_path, start_workers=False)
        self._client_cm = TestClient(self.app)
        self.client = self._client_cm.__enter__()

    def tearDown(self) -> None:
        self._client_cm.__exit__(None, None, None)
        self._tmpdir.cleanup()

    def _login(self, email: str, password: str, **headers: str) -> str:
        resp = self.client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
            headers=headers,
        )
        self.assertEqual(resp.status_code, 200)
        return str(resp.json()["token"])

    def _auth_headers(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def test_seed_catalog_and_auth_lifecycle(self) -> None:
        cat_resp = self.client.get("/api/categories/tree")
        self.assertEqual(cat_resp.status_code, 200)
        cat_data = cat_resp.json()
        self.assertEqual(len(cat_data["tree"]), 8)
        self.assertGreaterEqual(len(cat_data["flattened"]), 8)

        prod_resp = self.client.get("/api/products")
        self.assertEqual(prod_resp.status_code, 200)
        self.assertEqual(prod_resp.json()["total"], 48)

        vault_resp = self.client.get("/api/coupons/vault")
        self.assertEqual(vault_resp.status_code, 200)
        self.assertEqual(len(vault_resp.json()["wheel_coupons"]), 6)

        unauth = self.client.get("/api/auth/me")
        self.assertEqual(unauth.status_code, 401)

        reg = self.client.post(
            "/api/auth/register",
            json={
                "email": "newbuyer@temu-demo.local",
                "full_name": "New Buyer",
                "password": "StrongPassword123!",
            },
        )
        self.assertEqual(reg.status_code, 201)
        reg_token = reg.json()["token"]

        me = self.client.get(
            "/api/auth/me", headers=self._auth_headers(reg_token)
        )
        self.assertEqual(me.status_code, 200)
        self.assertEqual(
            me.json()["user"]["email"], "newbuyer@temu-demo.local"
        )

        buyer_token = self._login("buyer@temu-demo.local", "Buyer123!")
        buyer_me = self.client.get(
            "/api/auth/me", headers=self._auth_headers(buyer_token)
        )
        self.assertEqual(buyer_me.status_code, 200)
        self.assertEqual(buyer_me.json()["user"]["role"], "buyer")

        logout = self.client.post(
            "/api/auth/logout", headers=self._auth_headers(buyer_token)
        )
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(logout.json()["status"], "logged_out")

    def test_catalog_filters_reviews_and_cold_start_recs(self) -> None:
        for sort_mode in (
            "best_selling",
            "price_asc",
            "price_desc",
            "rating",
            "discount",
        ):
            r = self.client.get(f"/api/products?sort={sort_mode}")
            self.assertEqual(r.status_code, 200)
            self.assertTrue(r.json()["items"])

        flash = self.client.get("/api/products?flash_only=true")
        self.assertEqual(flash.status_code, 200)
        self.assertTrue(
            all(item["is_flash_deal"] for item in flash.json()["items"])
        )

        capped = self.client.get("/api/products?max_price_cents=2000")
        self.assertEqual(capped.status_code, 200)
        self.assertTrue(
            all(
                item["effective_cents"] <= 2000
                for item in capped.json()["items"]
            )
        )

        first_item = flash.json()["items"][0]
        sku = first_item["sku"]
        detail = self.client.get(f"/api/products/{sku}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["product"]["sku"], sku)

        missing = self.client.get("/api/products/SKU-DOES-NOT-EXIST")
        self.assertEqual(missing.status_code, 404)
        self.assertIn("error", missing.json())
        self.assertIn("code", missing.json()["error"])
        self.assertIn("message", missing.json()["error"])

        token = self._login("buyer@temu-demo.local", "Buyer123!")
        rev_post = self.client.post(
            f"/api/products/{sku}/reviews",
            json={"rating": 5, "comment": "Great factory-direct quality!"},
            headers=self._auth_headers(token),
        )
        self.assertEqual(rev_post.status_code, 201)
        self.assertIn("new_rating", rev_post.json())

        revs_get = self.client.get(f"/api/products/{sku}/reviews")
        self.assertEqual(revs_get.status_code, 200)
        self.assertTrue(
            any(
                "Great factory-direct quality!" in rv["comment"]
                for rv in revs_get.json()["reviews"]
            )
        )

        recs = self.client.get("/api/recommendations?limit=6")
        self.assertEqual(recs.status_code, 200)
        recs_data = recs.json()
        self.assertGreater(len(recs_data["items"]), 0)
        self.assertLessEqual(len(recs_data["items"]), 6)
        self.assertIsInstance(recs_data["matrix_stats"], dict)

    def test_wishlist_crud(self) -> None:
        token = self._login("buyer@temu-demo.local", "Buyer123!")
        sku = self.client.get("/api/products").json()["items"][0]["sku"]

        added = self.client.post(
            f"/api/wishlist/{sku}", headers=self._auth_headers(token)
        )
        self.assertEqual(added.status_code, 200)
        self.assertIn(sku, added.json()["skus"])

        fetched = self.client.get(
            "/api/wishlist", headers=self._auth_headers(token)
        )
        self.assertEqual(fetched.status_code, 200)
        self.assertIn(sku, fetched.json()["skus"])

        removed = self.client.delete(
            f"/api/wishlist/{sku}", headers=self._auth_headers(token)
        )
        self.assertEqual(removed.status_code, 200)
        self.assertNotIn(sku, removed.json()["skus"])

    def test_cart_variants_undo_redo_and_guest_login_merge(self) -> None:
        prod = self.client.get("/api/products").json()["items"][0]
        sku = prod["sku"]
        variants = prod.get("variants") or ["Standard"]
        var_a = variants[0]
        var_b = variants[1] if len(variants) > 1 else "Alt-Variant"

        guest_hdr = {"X-Session-Id": "guest-session-42"}
        r1 = self.client.post(
            "/api/cart/items",
            json={"sku": sku, "quantity": 1, "variant": var_a},
            headers=guest_hdr,
        )
        self.assertEqual(r1.status_code, 200)

        r2 = self.client.post(
            "/api/cart/items",
            json={"sku": sku, "quantity": 2, "variant": var_b},
            headers=guest_hdr,
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["item_count"], 3)

        patched = self.client.patch(
            f"/api/cart/items/{sku}?variant={var_a}",
            json={"quantity": 4},
            headers=guest_hdr,
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()["item_count"], 6)
        self.assertTrue(patched.json()["can_undo"])

        undone = self.client.post("/api/cart/undo", headers=guest_hdr)
        self.assertEqual(undone.status_code, 200)
        self.assertTrue(undone.json()["performed"])
        self.assertEqual(undone.json()["item_count"], 3)
        self.assertTrue(undone.json()["can_redo"])
        self.assertGreaterEqual(undone.json()["redo_depth"], 1)

        redone = self.client.post("/api/cart/redo", headers=guest_hdr)
        self.assertEqual(redone.status_code, 200)
        self.assertTrue(redone.json()["performed"])
        self.assertEqual(redone.json()["item_count"], 6)

        token = self._login(
            "buyer@temu-demo.local",
            "Buyer123!",
            **guest_hdr,
        )
        merged = self.client.get(
            "/api/cart", headers=self._auth_headers(token)
        )
        self.assertEqual(merged.status_code, 200)
        self.assertEqual(merged.json()["item_count"], 6)

        deleted = self.client.delete(
            f"/api/cart/items/{sku}?variant={var_b}",
            headers=self._auth_headers(token),
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json()["item_count"], 4)

    def test_spin_wheel_and_apply_coupon(self) -> None:
        token = self._login("buyer@temu-demo.local", "Buyer123!")
        hdrs = self._auth_headers(token)

        spin = self.client.post("/api/coupons/spin", headers=hdrs)
        self.assertEqual(spin.status_code, 200)
        spin_data = spin.json()
        won_code = spin_data["won_coupon"]["code"]
        self.assertGreaterEqual(spin_data["segment_index"], 0)
        self.assertLess(spin_data["segment_index"], 6)

        prod = self.client.get("/api/products").json()["items"][0]
        self.client.post(
            "/api/cart/items",
            json={"sku": prod["sku"], "quantity": 5, "variant": "Standard"},
            headers=hdrs,
        )

        applied = self.client.post(
            "/api/cart/apply-coupon",
            json={"code": won_code},
            headers=hdrs,
        )
        self.assertEqual(applied.status_code, 200)
        self.assertEqual(applied.json()["applied_coupon_code"], won_code)

        bad_coupon = self.client.post(
            "/api/cart/apply-coupon",
            json={"code": "INVALID_999"},
            headers=hdrs,
        )
        self.assertEqual(bad_coupon.status_code, 400)

    def test_checkout_polymorphic_payments_and_orders(self) -> None:
        token = self._login("buyer@temu-demo.local", "Buyer123!")
        hdrs = self._auth_headers(token)

        items = self.client.get("/api/products?sort=price_asc").json()["items"]
        prod = items[0]
        sku = prod["sku"]
        initial_stock = prod["stock"]
        initial_wallet = self.client.get("/api/auth/me", headers=hdrs).json()[
            "user"
        ]["wallet_cents"]

        self.client.post(
            "/api/cart/items",
            json={"sku": sku, "quantity": 2, "variant": "Standard"},
            headers=hdrs,
        )
        addr = {
            "full_name": "Demo Buyer",
            "line1": "123 University Rd",
            "city": "Karachi",
            "postal_code": "75300",
        }
        wallet_co = self.client.post(
            "/api/orders/checkout",
            json={"payment_method": "wallet", "shipping_address": addr},
            headers=hdrs,
        )
        self.assertEqual(wallet_co.status_code, 201)
        w_data = wallet_co.json()
        self.assertEqual(w_data["order"]["status"], "QUEUED")
        self.assertEqual(w_data["receipt"]["method"], "wallet")

        after_wallet = self.client.get("/api/auth/me", headers=hdrs).json()[
            "user"
        ]["wallet_cents"]
        self.assertEqual(
            after_wallet, initial_wallet - w_data["order"]["total_cents"]
        )

        after_prod = self.client.get(f"/api/products/{sku}").json()["product"]
        self.assertEqual(after_prod["stock"], initial_stock - 2)

        cart_after = self.client.get("/api/cart", headers=hdrs).json()
        self.assertEqual(cart_after["item_count"], 0)
        self.assertIsNone(cart_after["applied_coupon_code"])

        order_id = w_data["order"]["order_id"]
        orders_list = self.client.get("/api/orders", headers=hdrs)
        self.assertEqual(orders_list.status_code, 200)
        self.assertTrue(
            any(
                o["order_id"] == order_id
                for o in orders_list.json()["orders"]
            )
        )
        order_detail = self.client.get(
            f"/api/orders/{order_id}", headers=hdrs
        )
        self.assertEqual(order_detail.status_code, 200)

        self.client.post(
            "/api/cart/items",
            json={"sku": sku, "quantity": 1, "variant": "Standard"},
            headers=hdrs,
        )
        bad_card = self.client.post(
            "/api/orders/checkout",
            json={
                "payment_method": "card",
                "card_number": "4111111111111112",
                "shipping_address": addr,
            },
            headers=hdrs,
        )
        self.assertIn(bad_card.status_code, (400, 402))

        good_card = self.client.post(
            "/api/orders/checkout",
            json={
                "payment_method": "card",
                "card_number": "4111111111111111",
                "shipping_address": addr,
            },
            headers=hdrs,
        )
        self.assertEqual(good_card.status_code, 201)
        self.assertEqual(good_card.json()["receipt"]["method"], "card")

        self.client.post(
            "/api/cart/items",
            json={"sku": sku, "quantity": 1, "variant": "Standard"},
            headers=hdrs,
        )
        cod_co = self.client.post(
            "/api/orders/checkout",
            json={"payment_method": "cod", "shipping_address": addr},
            headers=hdrs,
        )
        self.assertEqual(cod_co.status_code, 201)
        self.assertEqual(cod_co.json()["receipt"]["method"], "cod")
        self.assertEqual(cod_co.json()["receipt"]["fee_cents"], 199)

    def test_admin_portal_rbac_products_and_order_advance(self) -> None:
        buyer_token = self._login("buyer@temu-demo.local", "Buyer123!")
        forbidden = self.client.get(
            "/api/admin/orders", headers=self._auth_headers(buyer_token)
        )
        self.assertEqual(forbidden.status_code, 403)

        admin_token = self._login("admin@temu-demo.local", "Admin123!")
        admin_hdrs = self._auth_headers(admin_token)

        created = self.client.post(
            "/api/admin/products",
            json={
                "sku": "SKU-NEW-900",
                "title": "Factory Smart Plug",
                "description": "Wi-Fi energy monitoring plug",
                "category_slug": "electronics",
                "manufacturer": "Shenzhen Direct",
                "original_cents": 2000,
                "base_cents": 999,
                "stock": 50,
            },
            headers=admin_hdrs,
        )
        self.assertEqual(created.status_code, 201)
        prod = created.json()["product"]
        self.assertTrue(prod["image_path"].startswith("/assets/products/"))
        self.assertTrue(prod["image_path"].endswith(".svg"))

        updated = self.client.patch(
            "/api/admin/products/SKU-NEW-900",
            json={"base_cents": 899, "stock": 60},
            headers=admin_hdrs,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["product"]["base_cents"], 899)

        self.client.post(
            "/api/cart/items",
            json={"sku": "SKU-NEW-900", "quantity": 1, "variant": "Standard"},
            headers=self._auth_headers(buyer_token),
        )
        co = self.client.post(
            "/api/orders/checkout",
            json={
                "payment_method": "wallet",
                "shipping_address": {
                    "full_name": "Buyer",
                    "line1": "10 Main St",
                    "city": "Karachi",
                    "postal_code": "75300",
                },
            },
            headers=self._auth_headers(buyer_token),
        )
        self.assertEqual(co.status_code, 201)
        order_id = co.json()["order"]["order_id"]

        admin_orders = self.client.get(
            "/api/admin/orders", headers=admin_hdrs
        )
        self.assertEqual(admin_orders.status_code, 200)

        adv = self.client.post(
            f"/api/admin/orders/{order_id}/advance", headers=admin_hdrs
        )
        self.assertEqual(adv.status_code, 200)
        self.assertEqual(adv.json()["order"]["status"], "PROCESSING")

        deleted = self.client.delete(
            "/api/admin/products/SKU-NEW-900", headers=admin_hdrs
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json()["deleted_sku"], "SKU-NEW-900")

    def test_diagnostics_endpoints(self) -> None:
        ov = self.client.get("/api/diagnostics/overview")
        self.assertEqual(ov.status_code, 200)
        ov_data = ov.json()
        self.assertIn("lab8_adts", ov_data)
        self.assertIn("lab7_concurrency", ov_data)
        self.assertIn("lab5_lab9_quality", ov_data)
        if not Path("docs/quality_reports/summary.json").exists():
            self.assertEqual(
                ov_data["lab5_lab9_quality"]["status"], "pending"
            )

        fault = self.client.post(
            "/api/diagnostics/fault-recovery-demo",
            json={"fail_at_index": 7},
        )
        self.assertEqual(fault.status_code, 200)
        f_data = fault.json()
        self.assertEqual(f_data["total_orders"], 20)
        self.assertEqual(f_data["processed_count"], 20)
        self.assertEqual(f_data["duplicate_count"], 0)
        self.assertEqual(f_data["lost_count"], 0)

        bench = self.client.post("/api/diagnostics/concurrency-benchmark")
        self.assertEqual(bench.status_code, 200)
        b_data = bench.json()
        self.assertEqual(b_data["ipc_counter"], 200_000)


class TestLifespanWorkers(unittest.TestCase):
    """Verify FastAPI lifespan starts and cleanly stops background workers."""

    def test_lifespan_with_workers_enabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "lifespan.db"
            app = create_app(db_path=db_path, start_workers=True)
            with TestClient(app) as client:
                resp = client.get("/api/diagnostics/overview")
                self.assertEqual(resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
