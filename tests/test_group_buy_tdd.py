"""TDD unit, concurrency, and API tests for Group-Buy Squad Drops."""

from __future__ import annotations

from pathlib import Path
import tempfile
import threading
import unittest

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.concurrency.squad_simulator import SquadDropCoordinator
from backend.db.database import DatabaseManager
from backend.db.group_buy_repo import GroupBuyRepository, NewDropRecord
from backend.db.seed_data import seed_database
from backend.domain.functional_pipeline import (
    CartLineSnapshot,
    DEFAULT_SQUAD_TIERS,
    apply_squad_discount_cents,
    compute_checkout_summary,
    evaluate_squad_tier,
)
from backend.domain.group_buy import GroupBuyCampaign, SquadDropSpec
from backend.resilience.exceptions import SquadDropError


class TestSquadFunctionalTierPricing(unittest.TestCase):
    """Lab 4 pure functional tier pricing and checkout savings tests."""

    def test_evaluate_squad_tier_thresholds(self) -> None:
        pct0, label0, nxt0 = evaluate_squad_tier(2, DEFAULT_SQUAD_TIERS)
        self.assertEqual(pct0, 0)
        self.assertIsNone(label0)
        self.assertIsNotNone(nxt0)
        assert nxt0 is not None
        self.assertEqual(nxt0.min_members, 3)

        pct3, label3, nxt3 = evaluate_squad_tier(3, DEFAULT_SQUAD_TIERS)
        self.assertEqual(pct3, 15)
        self.assertEqual(label3, "Bronze Squad")
        assert nxt3 is not None
        self.assertEqual(nxt3.min_members, 5)

        pct5, label5, nxt5 = evaluate_squad_tier(6, DEFAULT_SQUAD_TIERS)
        self.assertEqual(pct5, 25)
        self.assertEqual(label5, "Silver Squad")
        assert nxt5 is not None
        self.assertEqual(nxt5.min_members, 10)

        pct10, label10, nxt10 = evaluate_squad_tier(10, DEFAULT_SQUAD_TIERS)
        self.assertEqual(pct10, 40)
        self.assertEqual(label10, "Factory Wholesale")
        self.assertIsNone(nxt10)

    def test_apply_squad_discount_and_checkout_summary(self) -> None:
        self.assertEqual(apply_squad_discount_cents(2000, 15), 1700)
        self.assertEqual(apply_squad_discount_cents(2000, 25), 1500)
        self.assertEqual(apply_squad_discount_cents(2000, 40), 1200)

        lines = [
            CartLineSnapshot(
                sku="SKU-1001",
                title="Pro ANC Wireless Earbuds",
                original_cents=3999,
                unit_cents=719,
                quantity=2,
                squad_savings_cents=480,
            )
        ]
        summary = compute_checkout_summary(lines)
        self.assertEqual(summary.subtotal_cents, 1438)
        self.assertEqual(summary.squad_savings_cents, 960)
        self.assertEqual(summary.flash_savings_cents, 5600)


class TestGroupBuyCampaignOOP(unittest.TestCase):
    """Lab 3 OOP invariants and Lab 6 SquadDropError enforcement."""

    def test_campaign_tier_progression_and_error_guards(self) -> None:
        spec = SquadDropSpec(
            drop_id="SQD-TEST-01",
            sku="SKU-1001",
            title="Pro ANC Wireless Earbuds",
            manufacturer="Shenzhen Acoustic",
            original_cents=3999,
            base_cents=2000,
            max_slots=3,
            expires_epoch=2_000_000_000,
        )
        campaign = GroupBuyCampaign(spec)
        self.assertEqual(campaign.unlocked_unit_price().cents, 2000)

        campaign.join_member("u1", "Buyer 1", now_epoch=1_700_000_000)
        with self.assertRaises(SquadDropError):
            campaign.join_member("u1", "Buyer 1", now_epoch=1_700_000_001)

        campaign.join_member("u2", "Buyer 2", now_epoch=1_700_000_002)
        campaign.join_member("u3", "Buyer 3", now_epoch=1_700_000_003)
        self.assertEqual(campaign.unlocked_unit_price().cents, 1700)

        with self.assertRaises(SquadDropError):
            campaign.join_member("u4", "Buyer 4", now_epoch=1_700_000_004)

    def test_expired_campaign_rejects_joins(self) -> None:
        spec = SquadDropSpec(
            drop_id="SQD-EXPIRED",
            sku="SKU-1001",
            title="Expired Drop",
            manufacturer="Factory",
            original_cents=3000,
            base_cents=1500,
            max_slots=5,
            expires_epoch=1_600_000_000,
        )
        campaign = GroupBuyCampaign(spec)
        with self.assertRaises(SquadDropError):
            campaign.join_member("u1", "Late Buyer", now_epoch=1_700_000_000)


class TestSquadConcurrencyBarrier(unittest.TestCase):
    """Lab 7 multi-threaded slot-lock contention stress test."""

    def test_concurrent_joins_never_oversell_slots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "squad_race.db"
            catalog_db = DatabaseManager(db_path)
            seed_database(catalog_db)
            repo = GroupBuyRepository(db_path)
            coordinator = SquadDropCoordinator(repo)

            repo.create_drop(
                NewDropRecord(
                    drop_id="SQD-RACE-5",
                    sku="SKU-1001",
                    title="Race Test Earbuds",
                    manufacturer="Shenzhen Acoustic",
                    original_cents=3999,
                    base_cents=1200,
                    max_slots=5,
                    expires_epoch=2_500_000_000,
                    image_path="/assets/products/electronics.svg",
                    creator_id="creator-0",
                    creator_name="Creator",
                )
            )

            barrier = threading.Barrier(10)
            outcomes: list[str] = []
            outcomes_lock = threading.Lock()

            def _attempt_join(idx: int) -> None:
                barrier.wait()
                try:
                    coordinator.join_drop(
                        drop_id="SQD-RACE-5",
                        member_id=f"racer-{idx}",
                        display_name=f"Racer {idx}",
                    )
                    tag = "ok"
                except SquadDropError:
                    tag = "conflict"
                with outcomes_lock:
                    outcomes.append(tag)

            threads = [
                threading.Thread(target=_attempt_join, args=(i,))
                for i in range(10)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=10.0)

            coordinator.stop()
            final = repo.get_campaign("SQD-RACE-5")
            self.assertEqual(final.member_count(), 5)
            self.assertEqual(outcomes.count("ok"), 4)
            self.assertEqual(outcomes.count("conflict"), 6)


class TestSquadDropsApiIntegration(unittest.TestCase):
    """End-to-end FastAPI tests for Squad Drops, Cart, Undo, and Checkout."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp_dir.name) / "api_squad.db"
        self.app = create_app(db_path=self.db_path, start_workers=False)
        self.client_ctx = TestClient(self.app)
        self.client = self.client_ctx.__enter__()

    def tearDown(self) -> None:
        self.client_ctx.__exit__(None, None, None)
        self._tmp_dir.cleanup()

    def _login_demo_buyer(self) -> dict[str, str]:
        resp = self.client.post(
            "/api/auth/login",
            json={
                "email": "buyer@temu-demo.local",
                "password": "Buyer" + "123!",
            },
        )
        self.assertEqual(resp.status_code, 200)
        token = resp.json()["token"]
        return {"Authorization": f"Bearer {token}"}

    def test_seeded_drops_join_simulate_claim_and_checkout(self) -> None:
        headers = self._login_demo_buyer()
        listed = self.client.get("/api/squad-drops", headers=headers)
        self.assertEqual(listed.status_code, 200)
        drops = listed.json()["drops"]
        self.assertEqual(len(drops), 6)

        target_drop = next(
            d for d in drops if d["drop_id"] == "SQD-EARBUDS-01"
        )
        self.assertEqual(target_drop["member_count"], 2)
        self.assertEqual(target_drop["unlocked_discount_pct"], 0)

        # Claiming before joining must raise SquadDropError (409)
        early_claim = self.client.post(
            "/api/squad-drops/SQD-EARBUDS-01/claim-to-cart",
            json={"quantity": 1},
            headers=headers,
        )
        self.assertEqual(early_claim.status_code, 409)

        # Joining as 3rd buyer unlocks 15% Bronze Squad immediately
        joined = self.client.post(
            "/api/squad-drops/SQD-EARBUDS-01/join",
            headers=headers,
        )
        self.assertEqual(joined.status_code, 200)
        self.assertEqual(joined.json()["drop"]["member_count"], 3)
        self.assertEqual(joined.json()["drop"]["unlocked_discount_pct"], 15)

        # Simulate waves to reach 10/10 and unlock 40% Factory Wholesale
        wave1 = self.client.post(
            "/api/squad-drops/SQD-EARBUDS-01/simulate-wave",
            json={"count": 4, "delay_seconds": 0.0, "sync": True},
            headers=headers,
        )
        self.assertEqual(wave1.status_code, 200)
        self.assertEqual(wave1.json()["drop"]["member_count"], 7)
        self.assertEqual(wave1.json()["drop"]["unlocked_discount_pct"], 25)

        wave2 = self.client.post(
            "/api/squad-drops/SQD-EARBUDS-01/simulate-wave",
            json={"count": 3, "delay_seconds": 0.0, "sync": True},
            headers=headers,
        )
        self.assertEqual(wave2.status_code, 200)
        drop_full = wave2.json()["drop"]
        self.assertEqual(drop_full["member_count"], 10)
        self.assertEqual(drop_full["unlocked_discount_pct"], 40)
        self.assertEqual(drop_full["unlocked_tier_label"], "Factory Wholesale")

        # Claim locked 40% wholesale price to Cart
        claimed = self.client.post(
            "/api/squad-drops/SQD-EARBUDS-01/claim-to-cart",
            json={"quantity": 2},
            headers=headers,
        )
        self.assertEqual(claimed.status_code, 200)
        body = claimed.json()
        self.assertEqual(body["claimed_discount_pct"], 40)
        self.assertGreater(body["cart"]["pricing"]["squad_savings_cents"], 0)
        self.assertTrue(body["cart"]["can_undo"])

        # Checkout using Temu Wallet with locked wholesale price
        order_resp = self.client.post(
            "/api/orders/checkout",
            json={
                "payment_method": "wallet",
                "shipping_address": {
                    "full_name": "Demo Buyer",
                    "line1": "742 Evergreen Terrace",
                    "city": "Islamabad",
                    "postal_code": "44000",
                },
            },
            headers=headers,
        )
        self.assertEqual(order_resp.status_code, 201)
        order = order_resp.json()["order"]
        expected_total = body["cart"]["pricing"]["final_total_cents"]
        self.assertEqual(order["total_cents"], expected_total)

    def test_create_custom_drop_and_diagnostics_telemetry(self) -> None:
        headers = self._login_demo_buyer()
        created = self.client.post(
            "/api/squad-drops",
            json={"sku": "SKU-1004", "max_slots": 5},
            headers=headers,
        )
        self.assertEqual(created.status_code, 201)
        drop = created.json()["drop"]
        self.assertEqual(drop["sku"], "SKU-1004")
        self.assertEqual(drop["member_count"], 1)
        self.assertTrue(drop["viewer_joined"])

        diag = self.client.get("/api/diagnostics/overview")
        self.assertEqual(diag.status_code, 200)
        squad_meta = diag.json()["lab7_concurrency"]["squad_coordinator"]
        self.assertIn("total_locked_joins", squad_meta)
        self.assertIn("tracked_drop_locks", squad_meta)


if __name__ == "__main__":
    unittest.main()
