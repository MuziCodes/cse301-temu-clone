# Lab 03 — Object-Oriented Domain Core & UML Class Diagram

**Course:** CSE-301 Software Construction and Development (Fall 2026)  
**Project:** Temu Clone — Factory-Direct E-Commerce Platform  
**Modules Covered:** `backend/domain/money.py`, `backend/domain/users.py`, `backend/domain/products.py`, `backend/domain/payment.py`, `backend/domain/orders.py`, `backend/domain/group_buy.py`

---

## 1. UML Class Diagram (Mermaid)

```mermaid
classDiagram
    direction TB

    class Money {
        -_cents: int
        -_currency: str
        +from_dollars(amount: float | int, currency: str) Money$
        +cents: int
        +currency: str
        +to_float() float
        +apply_percent(pct: float) Money
        +percent_off(pct: float) Money
        +__add__(other: Money) Money
        +__sub__(other: Money) Money
        +__mul__(factor: int) Money
        +__eq__(other: object) bool
        +__lt__(other: Money) bool
        +__le__(other: Money) bool
        +__str__() str
    }

    class AbstractUser {
        <<abstract>>
        #_user_id: str
        #_email: str
        #_full_name: str
        -__password_hash: str
        -__salt: str
        +user_id: str
        +email: str
        +full_name: str
        +verify_password(raw_password: str) bool
        +role()* str
        +can_manage_catalog()* bool
    }

    class BuyerUser {
        -_wallet_balance: Money
        -_wishlist: list~str~
        +role() str
        +can_manage_catalog() bool
        +wallet_balance: Money
        +credit_wallet(amount: Money) None
        +debit_wallet(amount: Money) None
        +add_to_wishlist(sku: str) None
        +remove_from_wishlist(sku: str) None
        +wishlist: list~str~
    }

    class ManufacturerAdminUser {
        -_factory_name: str
        +role() str
        +can_manage_catalog() bool
        +factory_name: str
    }

    class ProductSpec {
        <<dataclass, frozen>>
        +sku: str
        +title: str
        +description: str
        +category_path: str
        +manufacturer: str
        +base_price: Money
        +original_price: Money
        +stock: int
        +rating: float
        +sold_count: int
        +variants: tuple~str, ...~
        +image_path: str
    }

    class FlashDealSpec {
        <<dataclass, frozen>>
        +flash_discount_pct: float
        +expires_epoch: int
    }

    class Product {
        #_sku: str
        #_title: str
        #_description: str
        #_category_path: str
        #_manufacturer: str
        -__base_price: Money
        -__original_price: Money
        #_stock: int
        #_rating: float
        #_sold_count: int
        #_variants: tuple~str, ...~
        #_image_path: str
        +effective_price() Money
        +discount_percent() int
        +reserve_stock(qty: int) None
        +restock(qty: int) None
    }

    class FlashDealProduct {
        -_flash_discount_pct: float
        -_expires_epoch: int
        +is_active(now_epoch: int | None) bool
        +effective_price(now_epoch: int | None) Money
        +discount_percent(now_epoch: int | None) int
    }

    class CategoryNode {
        +slug: str
        +name: str
        +children: list~CategoryNode~
        +product_skus: list~str~
        +add_child(node: CategoryNode) None
        +add_sku(sku: str) None
        +to_dict() dict~str, Any~
    }

    class PaymentReceipt {
        <<dataclass, frozen>>
        +transaction_id: str
        +method: str
        +charged_cents: int
        +fee_cents: int
        +status: str
        +reference: str
    }

    class PaymentProcessor {
        <<abstract>>
        +process(amount: Money, reference: str)* PaymentReceipt
    }

    class CardPaymentProcessor {
        -_last4: str
        +last4: str
        +process(amount: Money, reference: str) PaymentReceipt
    }

    class TemuWalletProcessor {
        -__balance: Money
        +get_balance() Money
        +process(amount: Money, reference: str) PaymentReceipt
    }

    class CashOnDeliveryProcessor {
        +COD_FEE_CENTS: int = 199
        +process(amount: Money, reference: str) PaymentReceipt
    }

    class OrderLineItem {
        <<dataclass, frozen>>
        +sku: str
        +title: str
        +unit_price_cents: int
        +quantity: int
        +variant: str
        +line_total: Money
    }

    class OrderSpec {
        <<dataclass, frozen>>
        +order_id: str
        +user_id: str
        +lines: tuple~OrderLineItem, ...~
        +subtotal: Money
        +discount: Money
        +shipping: Money
        +total: Money
        +payment_method: str
        +status: str
    }

    class Order {
        -_order_id: str
        -_user_id: str
        -_lines: list~OrderLineItem~
        -_subtotal: Money
        -_discount: Money
        -_shipping: Money
        -_total: Money
        -_payment_method: str
        -_status: str
        +advance_status() str
    }

    class SquadMember {
        <<dataclass, frozen>>
        +member_id: str
        +display_name: str
        +joined_at: int
        +is_simulated: bool
    }

    class SquadDropSpec {
        <<dataclass, frozen>>
        +drop_id: str
        +sku: str
        +title: str
        +manufacturer: str
        +base_cents: int
        +original_cents: int
        +max_slots: int
        +expires_epoch: int
        +tiers: tuple~SquadTierRule, ...~
    }

    class GroupBuyCampaign {
        -_spec: SquadDropSpec
        -__base_price: Money
        -__members: list~SquadMember~
        -__lock: Lock
        +member_count() int
        +unlocked_tier() tuple
        +unlocked_unit_price() Money
        +join_member(member_id, display_name) SquadMember
        +to_dict(viewer_id) dict~str, Any~
    }

    AbstractUser <|-- BuyerUser : Inheritance
    AbstractUser <|-- ManufacturerAdminUser : Inheritance
    Product <|-- FlashDealProduct : Inheritance
    PaymentProcessor <|-- CardPaymentProcessor : Inheritance
    PaymentProcessor <|-- TemuWalletProcessor : Inheritance
    PaymentProcessor <|-- CashOnDeliveryProcessor : Inheritance

    BuyerUser *-- Money : wallet_balance
    TemuWalletProcessor *-- Money : __balance
    Product *-- Money : __base_price / __original_price
    Order *-- OrderLineItem : Composition (owns lines)
    Order *-- Money : subtotal / discount / shipping / total
    CategoryNode o-- CategoryNode : Aggregation (children)
    CategoryNode o-- Product : Aggregation (product_skus)
    PaymentProcessor ..> PaymentReceipt : returns
    PaymentProcessor ..> Money : processes
    Product ..> ProductSpec : constructed from
    FlashDealProduct ..> FlashDealSpec : configured by
    Order ..> OrderSpec : constructed from
    GroupBuyCampaign *-- Money : __base_price
    GroupBuyCampaign *-- SquadMember : Composition (__members)
    GroupBuyCampaign ..> SquadDropSpec : configured by
```

---

## 2. OOP Pillar Mapping Summary

| OOP Principle | Where Applied | Concrete Mechanism |
| :--- | :--- | :--- |
| **Encapsulation** | `Money`, `AbstractUser`, `Product`, `TemuWalletProcessor` | Private/mangled attributes (`__password_hash`, `__salt`, `__base_price`, `__original_price`, `__balance`), defensive copies (`BuyerUser.wishlist`, `Order.lines`), invariant validation in constructors/mutators. |
| **Abstraction** | `AbstractUser`, `PaymentProcessor` | Python `abc.ABC` + `@abstractmethod` (`role()`, `can_manage_catalog()`, `process()`), preventing direct instantiation (`TypeError`). |
| **Inheritance** | `BuyerUser`/`ManufacturerAdminUser` -> `AbstractUser`; `FlashDealProduct` -> `Product`; `CardPaymentProcessor`/`TemuWalletProcessor`/`CashOnDeliveryProcessor` -> `PaymentProcessor` | Shared state/validation in base classes with specialized subclass attributes and overridden behavior. |
| **Polymorphism** | `Product.effective_price()` vs `FlashDealProduct.effective_price()`; `PaymentProcessor.process()` across Card/Wallet/COD; `AbstractUser.role()` & `can_manage_catalog()` | Uniform caller interface dispatching to concrete subclass behavior at runtime. |
| **Operator Overloading** | `Money` (`__add__`, `__sub__`, `__mul__`, `__rmul__`, `__eq__`, `__lt__`, `__le__`, `__str__`, `__repr__`) | Idiomatic value-object arithmetic (`Money(1500) + Money(500) == Money(2000)`), currency mismatch protection, and formatted currency output (`"$12.99"`). |
| **Composition** | `Order` -> `OrderLineItem`, `Order` -> `Money`, `BuyerUser` -> `Money` | `Order` copies `spec.lines` into its private `_lines` list; line items do not exist independently outside the order lifecycle. |
| **Aggregation** | `CategoryNode` -> `children` & `product_skus` | Hierarchical category tree references child `CategoryNode`s and product SKUs that exist independently in the catalog. |

---

## 3. Lab 3 Task 2 — Class & Method Specification Tables

### 3.1 `Money` (`backend/domain/money.py`)

| Method / Operation | Parameter -> Datatype (with example) | Format | Method-Specific Implementation (with example) | Return Type (with example) |
| :--- | :--- | :--- | :--- | :--- |
| `__init__` | `cents: int` (`1299`), `currency: str` (`"USD"`) | Value object constructor | Rejects `bool`/non-`int`, negative cents, or non-3-letter uppercase currency; stores `_cents = 1299`, `_currency = "USD"` | `None` |
| `from_dollars` | `amount: float \| int` (`12.99`), `currency: str` (`"USD"`) | `@classmethod` | Converts major units via `round(12.99 * 100) -> 1299` | `Money` (`Money(1299, "USD")`) |
| `apply_percent` | `pct: float` (`20.0`) | Percentage discount | Validates `0.0 <= pct <= 100.0`; `round(1000 * (100 - 20.0) / 100)` | `Money` (`Money(800, "USD")`) |
| `percent_off` | `pct: float` (`25.0`) | Discount portion | Validates `0.0 <= pct <= 100.0`; `round(1000 * 25.0 / 100)` | `Money` (`Money(250, "USD")`) |
| `__add__` | `other: Money` (`Money(500)`) | Operator `+` | Checks matching currency; `Money(1500 + 500, "USD")` | `Money` (`Money(2000, "USD")`) |
| `__sub__` | `other: Money` (`Money(500)`) | Operator `-` | Checks currency & `self >= other`; `Money(1500 - 500, "USD")` | `Money` (`Money(1000, "USD")`) |
| `__mul__` | `factor: int` (`3`) | Operator `*` | Rejects `factor < 0`; `Money(500 * 3, "USD")` | `Money` (`Money(1500, "USD")`) |
| `__str__` | *(none)* | String representation | Formats USD as `f"${cents / 100:.2f}"` (`1299 -> "$12.99"`) | `str` (`"$12.99"`) |

### 3.2 `AbstractUser`, `BuyerUser`, `ManufacturerAdminUser` (`backend/domain/users.py`)

| Class & Method | Parameter -> Datatype (with example) | Format | Method-Specific Implementation (with example) | Return Type (with example) |
| :--- | :--- | :--- | :--- | :--- |
| `AbstractUser.verify_password` | `raw_password: str` (`"Buyer123!"`) | Credential check | Computes PBKDF2-HMAC-SHA256 (120,000 rounds) with `__salt` and compares with `__password_hash` using `hmac.compare_digest` | `bool` (`True`) |
| `BuyerUser.role` | *(none)* | Polymorphic RBAC | Returns fixed buyer role identifier | `str` (`"buyer"`) |
| `BuyerUser.can_manage_catalog` | *(none)* | Polymorphic RBAC | Denies catalog mutation permission | `bool` (`False`) |
| `BuyerUser.credit_wallet` | `amount: Money` (`Money(2500)`) | Wallet mutator | Validates `amount.cents > 0`; `self._wallet_balance += Money(2500)` | `None` |
| `BuyerUser.debit_wallet` | `amount: Money` (`Money(1500)`) | Wallet mutator | Validates `amount.cents > 0` and `amount <= _wallet_balance`; subtracts `Money(1500)` | `None` |
| `BuyerUser.add_to_wishlist` | `sku: str` (`"SKU-001"`) | Wishlist mutator | Appends SKU if non-empty and not already present | `None` |
| `BuyerUser.wishlist` | *(none)* | Defensive observer | Returns `list(self._wishlist)` copy so callers cannot mutate internal list | `list[str]` (`["SKU-001", "SKU-002"]`) |
| `ManufacturerAdminUser.role` | *(none)* | Polymorphic RBAC | Returns fixed admin role identifier | `str` (`"admin"`) |
| `ManufacturerAdminUser.can_manage_catalog` | *(none)* | Polymorphic RBAC | Grants catalog creation/update/delete permission | `bool` (`True`) |

### 3.3 `Product`, `FlashDealProduct`, `CategoryNode` (`backend/domain/products.py`)

| Class & Method | Parameter -> Datatype (with example) | Format | Method-Specific Implementation (with example) | Return Type (with example) |
| :--- | :--- | :--- | :--- | :--- |
| `Product.__init__` | `spec: ProductSpec` (`ProductSpec(sku="SKU-100", ..., base_price=Money(1000), original_price=Money(2000), stock=10)`) | Spec dataclass constructor | Validates `base_price.cents > 0`, `original_price >= base_price`, `stock >= 0`; encapsulates prices in `__base_price`, `__original_price` | `None` |
| `Product.discount_percent` | *(none)* | Computed observer | `round(((2000 - 1000) / 2000) * 100)` | `int` (`50`) |
| `Product.reserve_stock` | `qty: int` (`4`) | Inventory mutator | Validates `0 < qty <= _stock`; decrements `_stock` from `10` to `6` | `None` |
| `Product.restock` | `qty: int` (`5`) | Inventory mutator | Validates `qty > 0`; increments `_stock` from `6` to `11` | `None` |
| `FlashDealProduct.is_active` | `now_epoch: int \| None` (`1700000000`) | Expiry check | Checks `(now_epoch or int(time.time())) < _expires_epoch` | `bool` (`True`) |
| `FlashDealProduct.effective_price` | `now_epoch: int \| None` (`1700000000`) | Polymorphic override | If active, returns `base_price.apply_percent(20.0)` (`Money(800)`); if expired, returns `base_price` (`Money(1000)`) | `Money` (`Money(800)`) |
| `CategoryNode.add_child` | `node: CategoryNode` (`CategoryNode("audio", "Audio")`) | Aggregation mutator | Appends child node to `self.children` | `None` |
| `CategoryNode.to_dict` | *(none)* | Recursive serializer | Recursively converts node, `product_skus`, and `children` to nested `dict` | `dict[str, Any]` (`{"slug": "electronics", ...}`) |

### 3.4 `PaymentProcessor` Hierarchy (`backend/domain/payment.py`)

| Class & Method | Parameter -> Datatype (with example) | Format | Method-Specific Implementation (with example) | Return Type (with example) |
| :--- | :--- | :--- | :--- | :--- |
| `CardPaymentProcessor.__init__` | `card_number: str` (`"4111111111111111"`) | Luhn validation | Strips separators, checks 13-19 digits and Luhn mod-10 checksum; raises `ValueError` on invalid card | `None` |
| `CardPaymentProcessor.process` | `amount: Money` (`Money(1599)`), `reference: str` (`"ORD-01"`) | Polymorphic payment | Validates `amount.cents > 0`; issues `CARD-...` receipt with `fee_cents=0`, `status="AUTHORIZED"` | `PaymentReceipt` |
| `TemuWalletProcessor.process` | `amount: Money` (`Money(1200)`), `reference: str` (`"ORD-04"`) | Polymorphic payment | Checks `amount <= __balance`; deducts `amount`; issues `WAL-...` receipt with `status="PAID"` | `PaymentReceipt` |
| `TemuWalletProcessor.get_balance` | *(none)* | Encapsulated observer | Returns remaining `__balance` (`Money(1800)`) | `Money` (`Money(1800)`) |
| `CashOnDeliveryProcessor.process` | `amount: Money` (`Money(1000)`), `reference: str` (`"ORD-06"`) | Polymorphic payment | Adds `COD_FEE_CENTS = 199`; `charged_cents = 1199`; `status="PENDING_COLLECTION"` | `PaymentReceipt` |

### 3.5 `Order`, `OrderLineItem`, `OrderSpec` (`backend/domain/orders.py`)

| Class & Method | Parameter -> Datatype (with example) | Format | Method-Specific Implementation (with example) | Return Type (with example) |
| :--- | :--- | :--- | :--- | :--- |
| `OrderLineItem.line_total` | *(none)* | `@property` | `Money(1299) * 2` | `Money` (`Money(2598)`) |
| `Order.__init__` | `spec: OrderSpec` (`OrderSpec(order_id="ORD-100", ...)`) | Composition constructor | Copies `spec.lines` into private `list[OrderLineItem]`; validates non-empty lines and valid status | `None` |
| `Order.lines` | *(none)* | Defensive observer | Returns `tuple(self._lines)` so internal list cannot be mutated externally | `tuple[OrderLineItem, ...]` |
| `Order.advance_status` | *(none)* | State transition | Advances along `("QUEUED", "PROCESSING", "PACKED", "SHIPPED", "DELIVERED")`; raises `ValueError` after `"DELIVERED"` | `str` (`"PROCESSING"`) |

### 3.6 `GroupBuyCampaign`, `SquadDropSpec`, `SquadMember` (`backend/domain/group_buy.py` — Signature Twist)

| Class & Method | Parameter -> Datatype (with example) | Format | Method-Specific Implementation (with example) | Return Type (with example) |
| :--- | :--- | :--- | :--- | :--- |
| `GroupBuyCampaign.__init__` | `spec: SquadDropSpec`, `initial_members: tuple[SquadMember, ...]` | Encapsulated campaign | Validates `max_slots >= 3`, `base_cents > 0`; stores private `__base_price`, `__members`, and `__lock` | `None` |
| `GroupBuyCampaign.unlocked_tier` | *(none)* | Delegates to Lab 4 FP | Calls `evaluate_squad_tier(member_count, tiers)` returning `(40, "Factory Wholesale", None)` at 10 buyers | `tuple[int, str \| None, SquadTierRule \| None]` |
| `GroupBuyCampaign.unlocked_unit_price` | *(none)* | Wholesale price calc | Applies tier % to `__base_price` via `apply_squad_discount_cents` (`799 -> Money(479)` at `-40%`) | `Money` (`Money(479)`) |
| `GroupBuyCampaign.join_member` | `member_id: str`, `display_name: str` | Thread-safe mutator | Acquires `__lock`, checks expiry/duplicate/capacity (raising `SquadDropError`), appends `SquadMember` | `SquadMember` |
| `GroupBuyCampaign.to_dict` | `viewer_id: str \| None` | API serializer | Serializes roster, tier cards, unlocked unit cents, savings, and `viewer_joined` flag | `dict[str, Any]` |
