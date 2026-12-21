"""Black-box TDD suite for ShoppingCart (Lab 9 Task 4 + Lab 8 + Lab 3)."""

import unittest

from backend.domain.cart import ShoppingCart
from backend.domain.money import Money


class TestShoppingCartTDD(unittest.TestCase):
    """Lab 9 Task 4 rules, variant keying, undo/redo, and merge."""

    def test_add_item_validation_and_quantity_increment(self) -> None:
        cart = ShoppingCart()
        with self.assertRaises(ValueError):
            cart.add_item("Broken", 0.0, 1)
        with self.assertRaises(ValueError):
            cart.add_item("Negative", -5.0, 1)
        with self.assertRaises(ValueError):
            cart.add_item("ZeroQty", 10.0, 0)

        cart.add_item("Earbuds", 12.50, 1, sku="SKU-1", variant="Black")
        cart.add_item("Earbuds", 12.50, 2, sku="SKU-1", variant="Black")
        cart.add_item(
            "Earbuds", Money(1250), 1, sku="SKU-1", variant="White"
        )

        self.assertEqual(cart.get_item_count(), 4)
        self.assertEqual(len(cart), 4)
        self.assertEqual(len(cart.items_snapshot()), 2)
        self.assertAlmostEqual(cart.get_total(), 50.0)
        self.assertEqual(cart.get_total_money(), Money(5000))

    def test_remove_and_update_quantity(self) -> None:
        cart = ShoppingCart()
        cart.add_item("Cable", 5.00, 2, sku="SKU-2", variant="1m")
        cart.add_item("Cable", 5.00, 1, sku="SKU-2", variant="2m")

        cart.update_quantity("SKU-2", 4, variant="1m")
        self.assertEqual(cart.get_item_count(), 5)

        with self.assertRaises(ValueError):
            cart.update_quantity("SKU-2", 0, variant="1m")
        with self.assertRaises(KeyError):
            cart.update_quantity("NOPE", 2)

        cart.remove_item("SKU-2", variant="2m")
        self.assertEqual(cart.get_item_count(), 4)
        with self.assertRaises(KeyError):
            cart.remove_item("SKU-2", variant="2m")

        cart.remove_item("SKU-2")
        self.assertEqual(cart.get_item_count(), 0)
        with self.assertRaises(KeyError):
            cart.remove_item("SKU-2")

    def test_discount_and_coupon_code(self) -> None:
        cart = ShoppingCart()
        cart.add_item("Lamp", 20.00, 1, sku="SKU-3")
        cart.apply_discount(25.0)
        cart.set_applied_coupon("WELCOME25")
        self.assertEqual(cart.applied_coupon_code, "WELCOME25")
        self.assertAlmostEqual(cart.get_total(), 15.00)
        self.assertEqual(cart.get_total_money(), Money(1500))

        with self.assertRaises(ValueError):
            cart.apply_discount(-1.0)
        with self.assertRaises(ValueError):
            cart.apply_discount(101.0)
        with self.assertRaises(ValueError):
            cart.apply_discount(float("nan"))
        with self.assertRaises(ValueError):
            cart.apply_discount(float("inf"))

    def test_invalid_name_and_non_finite_price_regressions(self) -> None:
        cart = ShoppingCart()
        with self.assertRaises(TypeError):
            cart.add_item(123, 10.0, 1)  # type: ignore[arg-type]
        for bad_price in [float("inf"), float("-inf"), float("nan")]:
            with self.assertRaises(ValueError):
                cart.add_item("Gadget", bad_price, 1)

    def test_undo_redo_and_history_depth(self) -> None:
        cart = ShoppingCart()
        self.assertFalse(cart.can_undo())
        self.assertFalse(cart.can_redo())
        self.assertFalse(cart.undo())

        cart.add_item("Mug", 10.0, 1, sku="SKU-4")
        cart.add_item("Mug", 10.0, 2, sku="SKU-4")
        self.assertEqual(cart.get_item_count(), 3)
        self.assertTrue(cart.can_undo())
        self.assertEqual(cart.history_depth(), (2, 0))

        self.assertTrue(cart.undo())
        self.assertEqual(cart.get_item_count(), 1)
        self.assertTrue(cart.can_redo())
        self.assertEqual(cart.history_depth(), (1, 1))

        self.assertTrue(cart.redo())
        self.assertEqual(cart.get_item_count(), 3)

        cart.undo()
        cart.add_item("Plate", 8.0, 1, sku="SKU-5")
        self.assertFalse(cart.can_redo())
        self.assertEqual(cart.get_item_count(), 2)

        cart.clear()
        self.assertEqual(cart.get_item_count(), 0)

    def test_merge_from_and_add_operator(self) -> None:
        c1 = ShoppingCart()
        c1.add_item("ItemA", 10.0, 1, sku="A")
        c2 = ShoppingCart()
        c2.add_item("ItemA", 10.0, 2, sku="A")
        c2.add_item("ItemB", 5.0, 1, sku="B")

        combined = c1 + c2
        self.assertEqual(combined.get_item_count(), 4)
        self.assertAlmostEqual(combined.get_total(), 35.0)
        self.assertEqual(c1.get_item_count(), 1)

        c1.merge_from(c2)
        self.assertEqual(c1.get_item_count(), 4)
        self.assertAlmostEqual(c1.get_total(), 35.0)


if __name__ == "__main__":
    unittest.main()
