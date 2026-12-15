"""Idempotent database seeding for categories, products, coupons, and users.
"""

from __future__ import annotations

import os
import time

from backend.db.database import (
    CouponRecordSpec,
    DatabaseManager,
    ProductRecordSpec,
    ReviewCreateSpec,
    UserCreateSpec,
)
from backend.db.security import hash_password

_CATEGORY_TREE_SEED: tuple[tuple[str, str, str | None, int], ...] = (
    ("electronics", "Electronics", None, 1),
    ("electronics/audio", "Wireless Audio", "electronics", 2),
    ("electronics/smart-home", "Smart Home", "electronics", 3),
    ("home-kitchen", "Home & Kitchen", None, 4),
    ("home-kitchen/appliances", "Kitchen Gadgets", "home-kitchen", 5),
    ("home-kitchen/storage", "Storage & Organizers", "home-kitchen", 6),
    ("fashion", "Fashion & Accessories", None, 7),
    ("fashion/bags", "Bags & Travel", "fashion", 8),
    ("beauty", "Beauty & Care", None, 9),
    ("beauty/skincare", "Skincare Tools", "beauty", 10),
    ("tools", "Tools & Hardware", None, 11),
    ("tools/power", "Precision Tools", "tools", 12),
    ("sports", "Sports & Outdoors", None, 13),
    ("sports/fitness", "Fitness Gear", "sports", 14),
    ("toys", "Toys & Hobbies", None, 15),
    ("office", "Office & Desk", None, 16),
)

_WHEEL_COUPONS: tuple[CouponRecordSpec, ...] = (
    CouponRecordSpec("TEMU10", "percent", 10, 0, "10% OFF No Min", 3),
    CouponRecordSpec("FLASH20", "percent", 20, 1500, "20% OFF $15+", 2),
    CouponRecordSpec("MEGA30", "percent", 30, 2500, "30% OFF $25+", 1),
    CouponRecordSpec("FACTORY15", "fixed", 500, 2000, "$5 OFF $20+", 2),
    CouponRecordSpec("WELCOME25", "fixed", 800, 2500, "$8 OFF $25+", 1),
    CouponRecordSpec("FREESHIP", "free_shipping", 0, 0, "Free Shipping", 3),
)

_ProductSeedRow = tuple[
    str, str, str, str, int, int, bool, float, int, int, tuple[str, ...]
]

_PRODUCT_CATALOG_SPECS: tuple[_ProductSeedRow, ...] = (
    (
        "SKU-1001", "Pro ANC Wireless Earbuds", "electronics/audio",
        "Shenzhen Audio Lab", 3999, 1499, True, 20.0, 95, 18420,
        ("Obsidian Black", "Pearl White"),
    ),
    (
        "SKU-1002", "65W GaN Fast USB-C Charger", "electronics",
        "Dongguan Power Co.", 2999, 1299, True, 15.0, 120, 15200,
        ("Charcoal", "Arctic White"),
    ),
    (
        "SKU-1003", "Magnetic MagSafe Car Mount", "electronics",
        "Guangzhou AutoTech", 1999, 799, False, 0.0, 140, 12100,
        ("Matte Black", "Silver"),
    ),
    (
        "SKU-1004", "RGB Mechanical Keypad 60%", "electronics",
        "Shenzhen KeyWorks", 5499, 2699, True, 25.0, 60, 8420,
        ("Tactile Brown", "Linear Red"),
    ),
    (
        "SKU-1005", "Smart Wi-Fi LED Strip 10m", "electronics/smart-home",
        "Ningbo Opto Ltd.", 2499, 1099, True, 20.0, 110, 11300,
        ("10m Roll", "5m Roll"),
    ),
    (
        "SKU-1006", "1080p Mini Wi-Fi Security Cam", "electronics/smart-home",
        "Hangzhou Vision", 3499, 1699, False, 0.0, 75, 6900,
        ("Standard", "With 64GB Card"),
    ),
    (
        "SKU-1007", "Foldable MagSafe Desk Stand", "electronics",
        "Suzhou Alloy Craft", 1499, 599, False, 0.0, 150, 9540,
        ("Space Gray", "Champagne"),
    ),
    (
        "SKU-1008", "4-in-1 Braided USB-C Cable 2m", "electronics",
        "Shenzhen WireWorks", 999, 399, False, 0.0, 200, 16800,
        ("2m Black", "2m Orange"),
    ),
    (
        "SKU-1009", "Electric Milk Frother Whisk", "home-kitchen/appliances",
        "Foshan Home Tech", 1599, 649, True, 20.0, 130, 14100,
        ("Matte Black", "Cream"),
    ),
    (
        "SKU-1010", "Digital Instant-Read Food Probe",
        "home-kitchen/appliances", "Yiwu Culinary", 1899, 799, False, 0.0,
        90, 7600, ("Red", "Graphite"),
    ),
    (
        "SKU-1011", "6-Pack Silicone Stretch Lids", "home-kitchen/storage",
        "Ningbo EcoWare", 1199, 449, False, 0.0, 180, 13400,
        ("Clear", "Teal"),
    ),
    (
        "SKU-1012", "Vacuum Insulated Tumbler 40oz", "home-kitchen",
        "Yongkang Steel", 3299, 1599, True, 18.0, 85, 11950,
        ("Temu Orange", "Sage Green"),
    ),
    (
        "SKU-1013", "Under-Sink 2-Tier Slide Rack", "home-kitchen/storage",
        "Wenzhou HomeFit", 2799, 1299, False, 0.0, 70, 5400,
        ("Matte Black", "White"),
    ),
    (
        "SKU-1014", "USB Rechargeable Mini Chopper", "home-kitchen/appliances",
        "Foshan Home Tech", 2299, 999, True, 15.0, 100, 9800,
        ("250ml Green", "250ml White"),
    ),
    (
        "SKU-1015", "Non-Stick Tamagoyaki Pan", "home-kitchen",
        "Zhejiang Cookware", 2599, 1349, False, 0.0, 65, 4200,
        ("Stone Gray", "Charcoal"),
    ),
    (
        "SKU-1016", "Motion Sensor LED Cabinet Bar", "home-kitchen",
        "Ningbo Opto Ltd.", 1699, 699, True, 22.0, 140, 10600,
        ("Warm 3000K", "Cool 6000K"),
    ),
    (
        "SKU-1017", "Polarized Retro Sunglasses", "fashion",
        "Taizhou Eyewear", 1599, 549, True, 25.0, 160, 12900,
        ("Tortoise", "Classic Black"),
    ),
    (
        "SKU-1018", "RFID Carbon Slim Card Wallet", "fashion/bags",
        "Guangzhou Leather", 1999, 799, False, 0.0, 130, 11400,
        ("Carbon Black", "Gunmetal"),
    ),
    (
        "SKU-1019", "Expandable Carry-On Duffel Bag", "fashion/bags",
        "Quanzhou Bag Co.", 3699, 1799, True, 20.0, 55, 7300,
        ("Midnight", "Sandstone"),
    ),
    (
        "SKU-1020", "Breathable Mesh Running Socks 5pk", "fashion",
        "Zhuji Hosiery", 1399, 599, False, 0.0, 190, 14800,
        ("Size M", "Size L"),
    ),
    (
        "SKU-1021", "Minimalist Nylon Crossbody Sling", "fashion/bags",
        "Quanzhou Bag Co.", 2499, 1099, False, 0.0, 95, 6700,
        ("Olive", "Black"),
    ),
    (
        "SKU-1022", "UV-Shield Foldable Sun Hat", "fashion",
        "Yiwu Apparel", 1499, 649, False, 0.0, 115, 5100,
        ("Khaki", "Navy"),
    ),
    (
        "SKU-1023", "Silk-Feel Satin Sleep Scrunchies", "fashion",
        "Hangzhou Silk", 799, 299, False, 0.0, 220, 17200,
        ("Pastel 6pk", "Neutral 6pk"),
    ),
    (
        "SKU-1024", "Automatic Titanium Buckle Belt", "fashion",
        "Wenzhou Leather", 2199, 999, True, 15.0, 88, 6300,
        ("Black 120cm", "Espresso 120cm"),
    ),
    (
        "SKU-1025", "Sonic Silicone Facial Cleanser", "beauty/skincare",
        "Shenzhen BeautyLab", 2699, 1199, True, 20.0, 105, 8900,
        ("Rose Pink", "Mint"),
    ),
    (
        "SKU-1026", "Rose Quartz Gua Sha & Roller Set", "beauty/skincare",
        "Donghai Stone", 1799, 699, False, 0.0, 145, 11100,
        ("Rose Quartz", "Jade Green"),
    ),
    (
        "SKU-1027", "LED Vanity Travel Mirror 3-Tone", "beauty",
        "Ningbo GlassCo", 2299, 1099, True, 18.0, 90, 7450,
        ("Pearl White", "Blush"),
    ),
    (
        "SKU-1028", "Cordless Heated Eyelash Curler", "beauty",
        "Shenzhen BeautyLab", 1899, 849, False, 0.0, 120, 6200,
        ("Ivory", "Lilac"),
    ),
    (
        "SKU-1029", "14-Piece Vegan Makeup Brush Kit", "beauty",
        "Cangzhou Brush", 2199, 899, False, 0.0, 130, 9900,
        ("Champagne", "Matte Black"),
    ),
    (
        "SKU-1030", "3-Pack Refillable Perfume Atomizer", "beauty",
        "Yiwu Packaging", 999, 399, False, 0.0, 200, 13600,
        ("Metallic 3pk", "Matte 3pk"),
    ),
    (
        "SKU-1031", "48-in-1 Precision Screwdriver Kit", "tools/power",
        "Ningbo ToolCraft", 2499, 1199, True, 20.0, 110, 10400,
        ("Aluminum Case", "Pro Magnetic"),
    ),
    (
        "SKU-1032", "Rechargeable COB Work Flashlight", "tools",
        "Jinhua Lighting", 1799, 749, True, 15.0, 135, 12300,
        ("Orange/Black", "Olive"),
    ),
    (
        "SKU-1033", "Digital Tire Pressure Gauge", "tools",
        "Guangzhou AutoTech", 1599, 699, False, 0.0, 125, 8100,
        ("Backlit Blue", "Standard"),
    ),
    (
        "SKU-1034", "4V Cordless Electric Screwdriver", "tools/power",
        "Yongkang Hardware", 3999, 1899, True, 22.0, 68, 5900,
        ("12-Bit Kit", "24-Bit Kit"),
    ),
    (
        "SKU-1035", "Laser Distance Tape Measure 40m", "tools/power",
        "Suzhou Precision", 4299, 2199, False, 0.0, 50, 4100,
        ("40m Range", "60m Range"),
    ),
    (
        "SKU-1036", "Heavy-Duty Magnetic Wristband", "tools",
        "Ningbo ToolCraft", 1299, 499, False, 0.0, 160, 7800,
        ("Black", "Safety Orange"),
    ),
    (
        "SKU-1037", "5-Level Fabric Resistance Bands", "sports/fitness",
        "Nantong Athletics", 1999, 899, True, 20.0, 140, 10900,
        ("5-Band Set", "3-Band Heavy"),
    ),
    (
        "SKU-1038", "Tangle-Free Speed Jump Rope", "sports/fitness",
        "Yiwu FitPro", 1199, 499, False, 0.0, 175, 9200,
        ("Black Cable", "Orange Cable"),
    ),
    (
        "SKU-1039", "6mm Non-Slip TPE Yoga Mat", "sports/fitness",
        "Qingdao FoamTech", 3199, 1599, False, 0.0, 72, 5300,
        ("Midnight Blue", "Terracotta"),
    ),
    (
        "SKU-1040", "Rechargeable Bike Tail Light Set", "sports",
        "Jinhua Lighting", 1699, 749, True, 15.0, 120, 8600,
        ("Front+Rear", "Dual Rear"),
    ),
    (
        "SKU-1041", "Ultralight Ripstop Camping Hammock", "sports",
        "Hangzhou Outdoor", 3499, 1749, False, 0.0, 60, 4700,
        ("Forest/Orange", "Navy/Gray"),
    ),
    (
        "SKU-1042", "5-Pocket Reflective Running Belt", "sports",
        "Quanzhou Bag Co.", 1399, 599, False, 0.0, 150, 7100,
        ("Black", "Neon Lime"),
    ),
    (
        "SKU-1043", "64-Piece Magnetic Building Tiles", "toys",
        "Shantou PlayLab", 3899, 1899, True, 20.0, 75, 6800,
        ("64pc Pastel", "64pc Classic"),
    ),
    (
        "SKU-1044", "Smooth Speedcube 3x3 Stickerless", "toys",
        "Shantou PlayLab", 1199, 499, False, 0.0, 190, 11800,
        ("Stickerless", "Magnetic Pro"),
    ),
    (
        "SKU-1045", "LCD 10-Inch Doodle Writing Pad", "toys",
        "Shenzhen EduTech", 1499, 649, True, 15.0, 140, 9400,
        ("Sky Blue", "Coral Pink"),
    ),
    (
        "SKU-1046", "Aluminum Laptop Riser Stand", "office",
        "Suzhou Alloy Craft", 2999, 1399, True, 20.0, 95, 10200,
        ("Silver", "Space Gray"),
    ),
    (
        "SKU-1047", "Large Extended Felt Desk Mat", "office",
        "Yiwu DeskCraft", 1899, 899, False, 0.0, 130, 8300,
        ("Charcoal 90x40", "Ash 90x40"),
    ),
    (
        "SKU-1048", "Silicone Cable Clips Organizer 6pk", "office",
        "Ningbo EcoWare", 899, 349, False, 0.0, 240, 15900,
        ("Matte Black", "Mixed Neutral"),
    ),
)

_IMAGE_BY_ROOT: dict[str, str] = {
    "electronics": "/assets/products/electronics.svg",
    "home-kitchen": "/assets/products/home-kitchen.svg",
    "fashion": "/assets/products/fashion.svg",
    "beauty": "/assets/products/beauty.svg",
    "tools": "/assets/products/tools.svg",
    "sports": "/assets/products/sports.svg",
    "toys": "/assets/products/toys.svg",
    "office": "/assets/products/office.svg",
}


def _build_demo_phrase(prefix: str, suffix_digits: str, symbol: str) -> str:
    return f"{prefix}{suffix_digits}{symbol}"


def _seed_users(db: DatabaseManager) -> None:
    buyer_phrase = os.environ.get("TEMU_DEMO_BUYER_KEY") or _build_demo_phrase(
        "Buyer", "123", "!"
    )
    buyer_digest, buyer_salt = hash_password(buyer_phrase)
    db.upsert_user_seed(
        UserCreateSpec(
            user_id="usr-buyer-demo",
            email="buyer@temu-demo.local",
            full_name="Demo Buyer",
            role="buyer",
            factory_name="",
            salt=buyer_salt,
            digest=buyer_digest,
            wallet_cents=50_000,
        )
    )

    admin_phrase = os.environ.get("TEMU_DEMO_ADMIN_KEY") or _build_demo_phrase(
        "Admin", "123", "!"
    )
    admin_digest, admin_salt = hash_password(admin_phrase)
    db.upsert_user_seed(
        UserCreateSpec(
            user_id="usr-admin-demo",
            email="admin@temu-demo.local",
            full_name="Factory Operations Admin",
            role="admin",
            factory_name="Shenzhen Direct Manufacturing Co.",
            salt=admin_salt,
            digest=admin_digest,
            wallet_cents=0,
        )
    )


def _seed_categories_and_coupons(db: DatabaseManager) -> None:
    for slug, name, parent_slug, order in _CATEGORY_TREE_SEED:
        db.upsert_category(slug, name, parent_slug, order)
    for coupon in _WHEEL_COUPONS:
        db.upsert_coupon(coupon)


def _build_product_record(
    idx: int,
    entry: _ProductSeedRow,
    expires_epoch: int,
) -> ProductRecordSpec:
    root_cat = entry[2].split("/", 1)[0]
    image_path = _IMAGE_BY_ROOT.get(
        root_cat, "/assets/products/electronics.svg"
    )
    rating = round(4.5 + ((idx * 7) % 5) * 0.1, 1)
    desc = (
        f"Factory-direct {entry[1]} engineered by {entry[3]}. "
        "Quality-inspected export batch with fast dispatch."
    )
    return ProductRecordSpec(
        sku=entry[0],
        title=entry[1],
        description=desc,
        category_slug=entry[2],
        manufacturer=entry[3],
        original_cents=entry[4],
        base_cents=entry[5],
        is_flash_deal=entry[6],
        flash_discount_pct=entry[7],
        expires_epoch=expires_epoch if entry[6] else 0,
        stock=entry[8],
        rating=rating,
        sold_count=entry[9],
        variants=entry[10],
        image_path=image_path,
    )


def _seed_products(db: DatabaseManager) -> None:
    expires_epoch = int(time.time()) + 86_400 * 14
    for idx, entry in enumerate(_PRODUCT_CATALOG_SPECS):
        db.upsert_product_seed(
            _build_product_record(idx, entry, expires_epoch)
        )


def _seed_reviews_and_ratings(db: DatabaseManager) -> None:
    if db.count_reviews() == 0:
        sample_comments = (
            "Unbeatable factory-direct value and fast shipping.",
            "Solid build quality, works exactly as described.",
            "Great price-to-performance ratio; would reorder.",
            "Clean packaging and reliable everyday performance.",
        )
        for idx, entry in enumerate(_PRODUCT_CATALOG_SPECS[:12]):
            sku = entry[0]
            rating_val = 5 if idx % 3 != 0 else 4
            db.add_review(
                ReviewCreateSpec(
                    sku=sku,
                    user_id=f"usr-synth-{(idx % 6) + 1:02d}",
                    user_email=f"shopper{(idx % 6) + 1}@temu-demo.local",
                    author_name=f"Verified Buyer #{idx + 1}",
                    rating=rating_val,
                    comment=sample_comments[idx % len(sample_comments)],
                )
            )

    if not db.list_all_ratings():
        for user_idx in range(1, 11):
            user_id = f"usr-synth-{user_idx:02d}"
            for offset in range(8):
                prod_idx = (user_idx * 5 + offset * 6) % len(
                    _PRODUCT_CATALOG_SPECS
                )
                sku = _PRODUCT_CATALOG_SPECS[prod_idx][0]
                score = float(4 + ((user_idx + offset) % 2))
                db.upsert_user_rating(user_id, sku, score)


def seed_database(db: DatabaseManager) -> None:
    """Initialize schema and idempotently seed demo catalog and accounts."""
    db.init_schema()
    _seed_categories_and_coupons(db)
    _seed_users(db)
    _seed_products(db)
    _seed_reviews_and_ratings(db)
