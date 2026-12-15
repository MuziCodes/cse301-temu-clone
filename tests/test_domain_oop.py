"""Black-box acceptance tests for Track A OOP Domain Core (Lab 3)."""

import hashlib
import time
import unittest

from backend.domain.money import Money
from backend.domain.orders import (
    ORDER_STATUSES,
    Order,
    OrderLineItem,
    OrderSpec,
)
from backend.domain.payment import (
    CardPaymentProcessor,
    CashOnDeliveryProcessor,
    PaymentProcessor,
    PaymentReceipt,
    TemuWalletProcessor,
)
from backend.domain.products import (
    CategoryNode,
    FlashDealProduct,
    FlashDealSpec,
    Product,
    ProductSpec,
)
from backend.domain.users import (
    AbstractUser,
    BuyerUser,
    ManufacturerAdminUser,
)


def _hash_pw(raw_password: str, salt: str) -> str:
    """Compute PBKDF2-HMAC-SHA256 hex digest matching domain users."""
    return hashlib.pbkdf2_hmac(
        "sha256",
        raw_password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()


class TestMoney(unittest.TestCase):
    """Tests for Money value object encapsulation and operators."""

    def test_construction_and_formatting(self) -> None:
        m = Money(1299)
        self.assertEqual(m.cents, 1299)
        self.assertEqual(m.currency, "USD")
        self.assertAlmostEqual(m.to_float(), 12.99)
        self.assertEqual(str(m), "$12.99")

    def test_from_dollars(self) -> None:
        self.assertEqual(Money.from_dollars(12.99), Money(1299))
        self.assertEqual(Money.from_dollars(10), Money(1000))

    def test_validation_rejects_invalid_inputs(self) -> None:
        with self.assertRaises(ValueError):
            Money(-1)
        with self.assertRaises((TypeError, ValueError)):
            Money(12.5)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            Money(100, currency="us")
        with self.assertRaises(ValueError):
            Money(100, currency="usd")

    def test_arithmetic_and_comparisons(self) -> None:
        a = Money(1500)
        b = Money(500)
        self.assertEqual(a + b, Money(2000))
        self.assertEqual(a - b, Money(1000))
        self.assertEqual(b * 3, Money(1500))
        self.assertTrue(b < a)
        self.assertTrue(b <= a)
        self.assertTrue(a <= Money(1500))

    def test_arithmetic_error_cases(self) -> None:
        usd = Money(500, "USD")
        eur = Money(500, "EUR")
        with self.assertRaises(ValueError):
            _ = usd + eur
        with self.assertRaises(ValueError):
            _ = usd - eur
        with self.assertRaises(ValueError):
            _ = Money(100) - Money(200)
        with self.assertRaises(ValueError):
            _ = usd * -2

    def test_percent_methods(self) -> None:
        m = Money(1000)
        self.assertEqual(m.apply_percent(20.0), Money(800))
        self.assertEqual(m.apply_percent(0.0), Money(1000))
        self.assertEqual(m.apply_percent(100.0), Money(0))
        off = m.percent_off(25.0)
        self.assertIsInstance(off, Money)
        self.assertGreaterEqual(off.cents, 0)
        self.assertLessEqual(off.cents, m.cents)
        with self.assertRaises(ValueError):
            m.apply_percent(-5.0)
        with self.assertRaises(ValueError):
            m.apply_percent(101.0)
        with self.assertRaises(ValueError):
            m.percent_off(-1.0)


class TestUsers(unittest.TestCase):
    """Tests for AbstractUser, BuyerUser, and ManufacturerAdminUser."""

    def test_abstract_user_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            AbstractUser(  # type: ignore[abstract]
                user_id="u-0",
                email="a@b.c",
                full_name="Test",
                password_hash="abc",
                salt="salt",
            )

    def test_buyer_user_behavior(self) -> None:
        salt = "buyer-salt-01"
        pw_hash = _hash_pw("Buyer123!", salt)
        buyer = BuyerUser(
            user_id="u-buyer-1",
            email="buyer@temu-demo.local",
            full_name="Demo Buyer",
            password_hash=pw_hash,
            salt=salt,
            wallet_balance=Money(5000),
        )
        self.assertEqual(buyer.role(), "buyer")
        self.assertFalse(buyer.can_manage_catalog())
        self.assertTrue(buyer.verify_password("Buyer123!"))
        self.assertFalse(buyer.verify_password("WrongPass!"))

        buyer.credit_wallet(Money(2500))
        self.assertEqual(buyer.wallet_balance, Money(7500))
        buyer.debit_wallet(Money(1500))
        self.assertEqual(buyer.wallet_balance, Money(6000))
        with self.assertRaises(ValueError):
            buyer.debit_wallet(Money(99999))

        buyer.add_to_wishlist("SKU-001")
        buyer.add_to_wishlist("SKU-002")
        wl_copy = buyer.wishlist
        wl_copy.append("MUTATED")
        self.assertEqual(buyer.wishlist, ["SKU-001", "SKU-002"])
        buyer.remove_from_wishlist("SKU-001")
        self.assertEqual(buyer.wishlist, ["SKU-002"])

    def test_manufacturer_admin_user(self) -> None:
        salt = "admin-salt-01"
        pw_hash = _hash_pw("Admin123!", salt)
        admin = ManufacturerAdminUser(
            user_id="u-admin-1",
            email="admin@temu-demo.local",
            full_name="Factory Admin",
            password_hash=pw_hash,
            salt=salt,
            factory_name="Shenzhen Direct Co.",
        )
        self.assertEqual(admin.role(), "admin")
        self.assertTrue(admin.can_manage_catalog())
        self.assertEqual(admin.factory_name, "Shenzhen Direct Co.")
        self.assertTrue(admin.verify_password("Admin123!"))


class TestProductsAndCategories(unittest.TestCase):
    """Tests for Product, FlashDealProduct, and CategoryNode."""

    def _make_spec(self, **overrides: object) -> ProductSpec:
        defaults: dict[str, object] = {
            "sku": "SKU-100",
            "title": "Wireless Earbuds",
            "description": "Factory-direct ANC earbuds",
            "category_path": "electronics/audio",
            "manufacturer": "Shenzhen Audio",
            "base_price": Money(1000),
            "original_price": Money(2000),
            "stock": 10,
        }
        defaults.update(overrides)
        return ProductSpec(**defaults)  # type: ignore[arg-type]

    def test_product_validation_and_stock(self) -> None:
        with self.assertRaises(ValueError):
            Product(self._make_spec(base_price=Money(0)))
        with self.assertRaises(ValueError):
            Product(
                self._make_spec(
                    base_price=Money(2500),
                    original_price=Money(2000),
                )
            )
        with self.assertRaises(ValueError):
            Product(self._make_spec(stock=-1))

        prod = Product(self._make_spec())
        self.assertEqual(prod.effective_price(), Money(1000))
        self.assertEqual(prod.discount_percent(), 50)
        prod.reserve_stock(4)
        self.assertEqual(prod.stock, 6)
        with self.assertRaises(ValueError):
            prod.reserve_stock(0)
        with self.assertRaises(ValueError):
            prod.reserve_stock(10)
        prod.restock(5)
        self.assertEqual(prod.stock, 11)
        with self.assertRaises(ValueError):
            prod.restock(0)

    def test_flash_deal_product_active_and_expired(self) -> None:
        now = int(time.time())
        spec = self._make_spec()
        active_deal = FlashDealProduct(
            spec,
            FlashDealSpec(flash_discount_pct=20.0, expires_epoch=now + 3600),
        )
        self.assertTrue(active_deal.is_active(now_epoch=now))
        self.assertEqual(
            active_deal.effective_price(now_epoch=now), Money(800)
        )
        self.assertGreaterEqual(active_deal.discount_percent(), 50)

        expired_deal = FlashDealProduct(
            spec,
            FlashDealSpec(flash_discount_pct=20.0, expires_epoch=now - 60),
        )
        self.assertFalse(expired_deal.is_active(now_epoch=now))
        self.assertEqual(
            expired_deal.effective_price(now_epoch=now), Money(1000)
        )

    def test_category_node_aggregation(self) -> None:
        root = CategoryNode(slug="electronics", name="Electronics")
        child = CategoryNode(slug="audio", name="Audio")
        child.add_sku("SKU-100")
        root.add_child(child)
        root.add_sku("SKU-101")
        data = root.to_dict()
        self.assertEqual(data["slug"], "electronics")
        self.assertEqual(data["name"], "Electronics")
        self.assertEqual(len(data["children"]), 1)
        self.assertIn("SKU-101", data["product_skus"])


class TestPaymentsAndOrders(unittest.TestCase):
    """Tests for PaymentProcessor polymorphism and Order lifecycle."""

    def test_payment_processor_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            PaymentProcessor()  # type: ignore[abstract]

    def test_card_payment_processor_luhn(self) -> None:
        proc = CardPaymentProcessor("4111111111111111")
        receipt = proc.process(Money(1599), "ORD-01")
        self.assertIsInstance(receipt, PaymentReceipt)
        self.assertEqual(receipt.method, "card")
        self.assertEqual(receipt.charged_cents, 1599)
        self.assertEqual(receipt.fee_cents, 0)
        self.assertEqual(receipt.status, "AUTHORIZED")

        with self.assertRaises(ValueError):
            CardPaymentProcessor("4111111111111112").process(
                Money(1599), "ORD-02"
            )
        with self.assertRaises(ValueError):
            proc.process(Money(0), "ORD-03")

    def test_temu_wallet_processor(self) -> None:
        wallet = TemuWalletProcessor(Money(3000))
        receipt = wallet.process(Money(1200), "ORD-04")
        self.assertEqual(receipt.method, "wallet")
        self.assertEqual(receipt.charged_cents, 1200)
        self.assertEqual(receipt.fee_cents, 0)
        self.assertEqual(receipt.status, "PAID")
        self.assertEqual(wallet.get_balance(), Money(1800))

        with self.assertRaises(ValueError):
            wallet.process(Money(2500), "ORD-05")
        self.assertEqual(wallet.get_balance(), Money(1800))

    def test_cash_on_delivery_processor(self) -> None:
        cod = CashOnDeliveryProcessor()
        self.assertEqual(cod.COD_FEE_CENTS, 199)
        receipt = cod.process(Money(1000), "ORD-06")
        self.assertEqual(receipt.method, "cod")
        self.assertEqual(receipt.fee_cents, 199)
        self.assertEqual(receipt.charged_cents, 1199)
        self.assertEqual(receipt.status, "PENDING_COLLECTION")

    def test_order_composition_and_status_progression(self) -> None:
        line = OrderLineItem(
            sku="SKU-100",
            title="Wireless Earbuds",
            unit_price_cents=1299,
            quantity=2,
            variant="Black",
        )
        self.assertEqual(line.line_total, Money(2598))

        spec = OrderSpec(
            order_id="ORD-100",
            user_id="u-buyer-1",
            lines=(line,),
            subtotal=Money(2598),
            discount=Money(0),
            shipping=Money(0),
            total=Money(2598),
            payment_method="wallet",
        )
        order = Order(spec)
        self.assertEqual(order.status, "QUEUED")
        self.assertEqual(len(order.lines), 1)
        self.assertEqual(
            ORDER_STATUSES,
            ("QUEUED", "PROCESSING", "PACKED", "SHIPPED", "DELIVERED"),
        )
        self.assertEqual(order.advance_status(), "PROCESSING")
        self.assertEqual(order.advance_status(), "PACKED")
        self.assertEqual(order.advance_status(), "SHIPPED")
        self.assertEqual(order.advance_status(), "DELIVERED")
        with self.assertRaises(ValueError):
            order.advance_status()


if __name__ == "__main__":
    unittest.main()
