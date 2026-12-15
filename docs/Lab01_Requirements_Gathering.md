# Requirements Gathering Template (Version 1.0)

- **PROJECT NAME:** Temu Clone — Factory-Direct E-Commerce Platform (CSE-301 Application #29)
- **PHASE:** Phase 1 — Requirements Gathering, Analysis & Foundation
- **DATE:** 12/15/2026
- **PREPARED BY:** [Student Name] ([Student ID]) — Department of Computer Science, UIT University (CSE-301 Software Construction & Development, Fall 2026)

---

## VERSION HISTORY

| VERSION # | IMPLEMENTED BY | APPROVED BY | APPROVAL DATE |
| :--- | :--- | :--- | :--- |
| 1.0 | [Student Name] ([Student ID]) | Course Instructor, CSE-301 | 12/15/2026 |
| 1.1 | [Student Name] ([Student ID]) | Course Instructor, CSE-301 | 12/15/2026 |
| 1.2 | [Student Name] ([Student ID]) | Course Instructor, CSE-301 | 12/15/2026 |

---

## Project Plan

### DESCRIPTION/PURPOSE OF PROJECT

Temu Clone (CSE-301 Assignment Application #29) is an offline-resilient, factory-direct e-commerce web application offering deeply discounted consumer goods directly from manufacturers. The system bridges direct-from-factory pricing, gamified promotional mechanics (Spin-the-Wheel Coupon Vault and Lightning Deals), real-time inventory/order fulfillment, and transparent user–item collaborative filtering recommendations.

Beyond functional e-commerce delivery, the project is architected to demonstrate every Software Construction & Development concept taught across UIT University CSE-301 Labs 1–11: structured requirements and project planning (Labs 1–2), object-oriented domain modeling with encapsulation and polymorphism (Lab 3), pure functional programming pipelines (Lab 4), automated static analysis and refactoring (Lab 5), fault-tolerant retry and atomic JSON checkpoint recovery (Lab 6), multithreaded order workers and multiprocessing analytics benchmarks (Lab 7), custom ADTs including two-stack undo/redo, FIFO queue, and CSR sparse matrix (Lab 8), strict TDD `unittest` suites (Lab 9), a responsive offline-safe UI (Lab 10), and feature-branch Git workflow (Lab 11).

### SCOPE OF PROJECT

**In Scope:**
- **Buyer Storefront:** Instant keyword search, nested category filtering, maximum price slider, Lightning Deals filter with live countdown, sort controls (best selling, price ascending/descending, top rated), product detail modal with variant selection and verified customer reviews, wishlist management, and personalized "Recommended For You" feed powered by `SparseMatrix` cosine similarity.
- **Gamification & Functional Pricing:** Interactive HTML5 Canvas Spin-the-Wheel Coupon Vault awarding server-validated discount codes (`TEMU10`, `FLASH20`, `MEGA30`, `FACTORY15`, `WELCOME25`, `FREESHIP`) evaluated through a pure functional `map`/`filter`/`reduce` pricing pipeline with free-shipping thresholds (`$25.00`).
- **Shopping Cart & Multi-Step Checkout:** Slide-out cart drawer keyed by `(sku, variant)` with two-stack Undo/Redo (`CartUndoRedoManager`), guest-to-authenticated cart merge on login, and polymorphic checkout across `CardPaymentProcessor` (Luhn check), `TemuWalletProcessor` (atomic SQLite balance debit), and `CashOnDeliveryProcessor` (`$1.99` COD handling fee).
- **Manufacturer / Admin Portal:** Role-guarded (`ManufacturerAdminUser`) CRUD catalog management and manual order status advancement (`QUEUED` -> `PROCESSING` -> `PACKED` -> `SHIPPED` -> `DELIVERED`).
- **SCD System Monitor Drawer:** Live interactive diagnostics panel inside the web UI exposing Lab 6 batch settlement fault injection & recovery, Lab 7 thread vs. process benchmark (`200,000` shared IPC counter), Lab 8 ADT inspection (`Stack`, `OrderQueue`, `SparseMatrix`), and Lab 5/9 static analysis & test reports.
- **Offline-Resilient Single-Command Runtime:** Pure Python 3.13 + FastAPI + SQLite (`sqlite3`) + locally bundled SVG product artwork served on `http://127.0.0.1:8000` via `.venv/bin/python run.py` with zero external CDN calls or Node build step.

**Out of Scope:**
- External payment gateway PCI-DSS network calls (simulated via local Luhn validation, atomic SQLite wallet ledger, and COD processor).
- Multi-region cloud deployment or external CDN asset hosting (intentionally excluded to guarantee 100% offline lab demo reliability).
- Live email/SMS carrier integrations.

### TIMELINE AND METHODOLOGY

Methodology: Iterative 8-Phase AI-Assisted Incremental Construction + Test-Driven Development (TDD) on isolated Lab 11 Git feature branches merged sequentially into `main`.

| DATE | MILESTONES | GOAL | DEPENDENCIES | RESOURCES | OUTCOME |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 12/15/2026 | Milestone 1: Environment & Phase 1 Foundation | Set up isolated `.venv`, standalone Git repo, package scaffolds, and Lab 1–2 documentation. | Python 3.13.5, `requirements-dev.txt`, UIT Lab 1–2 templates | Developer workstation, Git 2.47, `python-docx`, `openpyxl` | Clean `main` + merged `feat/project-foundation-docs` |
| 12/15/2026 | Milestone 2A: OOP Domain Core & UML (Lab 3) | Implement `Money`, `AbstractUser`, `Product`/`FlashDealProduct`, `PaymentProcessor`, `Order`, UML docs, and unit tests. | Milestone 1 package scaffolds | Python 3.13, `unittest`, `mypy`, `pylint` | Merged `feat/domain-oop-core` passing all OOP tests |
| 12/15/2026 | Milestone 2B: Functional Pricing Pipeline (Lab 4) | Implement frozen DTOs, `compose()`, `map`/`filter`/`reduce` pipelines, recursion, lazy generator, and FP tests. | Milestone 1 package scaffolds | Python 3.13, `unittest`, `flake8`, `mypy` | Merged `feat/functional-pricing-pipeline` |
| 12/15/2026 | Milestone 2C: Custom ADTs & Concurrency (Labs 7–8) | Implement `Stack`, `CartUndoRedoManager`, `OrderQueue`, `SparseMatrix`, `ShoppingCart`, `OrderDispatcher`, and `analytics_parallel`. | Milestone 1 package scaffolds | Python `threading`, `multiprocessing` (`spawn`), `unittest` | Merged `feat/custom-adts-and-concurrency` |
| 12/15/2026 | Milestone 2D: Fault Tolerance & Recovery (Lab 6) | Implement `TemuAppError` hierarchy, `execute_with_retry()`, and 3-file atomic JSON checkpoint batch settlement. | Milestone 1 package scaffolds | Python `json`, `os.replace`, `unittest` | Merged `feat/fault-tolerance-recovery` |
| 12/16/2026 | Milestone 3: Persistence, Security & FastAPI (Labs 5, 6, 9) | Implement PBKDF2/HMAC auth, SQLite WAL `DatabaseManager`, 48-product seeder, REST routers, `run.py`, and integration tests. | Milestones 2A–2D merged into `main` | FastAPI, Uvicorn, Pydantic, SQLite3, `httpx` | Merged `feat/tdd-sqlite-fastapi` |
| 12/16/2026 | Milestone 4: Offline-Safe Temu Web UI (Lab 10) | Build Pure HTML5/CSS3/Vanilla JS storefront, Wheel, Cart Drawer, Checkout, Admin Portal, Monitor, and local SVGs. | Milestone 3 REST API contracts | HTML5, CSS3, ES Modules, local SVG artwork | Merged `feat/temu-web-ui` |
| 12/16/2026 | Milestone 5: Quality Gates, Deliverables & Release | Run static analysis (`flake8`, `pylint`, `mypy`, `bandit`), capture browser screenshots, generate `.docx`/`.xlsx`, tag `v1.0.0`. | Milestones 1–4 merged into `main` | Brave Browser, `run_quality_checks.py`, `generate_deliverables.py` | Tagged `v1.0.0` submission package |

---

## Project Description

### PROJECT STAKEHOLDER SCENARIOS

1. **Price-Conscious Consumer (Buyer — `BuyerUser`):**
   - *Goal:* Discover deeply discounted factory-direct goods, spin the Coupon Vault wheel for promotional codes, inspect product variants and reviews, manage cart items with instant Undo/Redo safety, and complete checkout using Card, Temu Wallet, or Cash on Delivery while tracking fulfillment stages.
   - *Objective:* Complete end-to-end discovery-to-order placement offline in under 60 seconds with transparent savings breakdowns (`Original Price`, `Flash Savings`, `Coupon Discount`, `Shipping`, `Final Total`).
2. **Manufacturer / Factory Merchant (Admin — `ManufacturerAdminUser`):**
   - *Goal:* Publish new factory-direct SKUs, adjust stock and base/flash pricing, monitor incoming buyer orders, and manually override or verify fulfillment state transitions (`QUEUED` -> `DELIVERED`).
   - *Objective:* Maintain accurate catalog inventory and order SLA visibility from a unified Admin Portal modal without direct database access.
3. **CSE-301 Course Instructor / Lab Evaluator:**
   - *Goal:* Inspect live software construction principles during final lab evaluation—verifying OOP polymorphism, functional purity, static analysis scores (`>= 9.50/10` Pylint, 0 Flake8/Mypy/Bandit issues), Lab 6 zero-loss crash recovery, Lab 7 IPC shared-counter accuracy (`200,000`), Lab 8 ADT state inspection, Lab 9 TDD test pass rates, and Lab 11 Git history.
   - *Objective:* Trigger and observe all course demonstrations in real time via the SCD System Monitor drawer and CLI verification commands without internet dependency.
4. **Solo Student Developer / Project Maintainer (`[Student Name]`):**
   - *Goal:* Deliver a clean, maintainable, well-tested codebase and complete UIT template-compliant portfolio (`docs/` + `deliverables/`) across 8 structured prompt phases.

### CONSTRAINTS & RESTRICTIONS

| CONSTRAINT | ISSUE/SOLUTION |
| :--- | :--- |
| 100% Offline Lab Demo Environment | **Issue:** Campus lab machines may lack internet access or block external CDNs, breaking fonts, Tailwind/React builds, or remote product images. **Solution:** Eliminate Node/npm build steps completely; serve Pure HTML5/CSS3/Vanilla ES Modules and locally bundled SVG product illustrations directly from FastAPI static routes. |
| Strict Static Analysis Thresholds (Lab 5) | **Issue:** Complex domain constructors and multi-route APIs easily violate `.flake8` (79-char lines), `.pylintrc` (`max-args=8`, `max-locals=18`), `mypy` (`disallow_untyped_defs=true`), and `bandit` (`B105`/`B311`). **Solution:** Use `@dataclass(frozen=True)` parameter specs (`ProductSpec`, `OrderSpec`), full PEP 484 type annotations, `secrets.randbelow` instead of `random`, and environment-resolved session keys. |
| Shared-Filesystem (`vmhgfs-fuse`) Virtual Environment & Git Ownership | **Issue:** Host shared folders (`vmhgfs-fuse`) disallow POSIX symlinks during `venv` creation and trigger Git `dubious ownership` checks. **Solution:** Build `.venv` cleanly with `--copies`/symlink fallback, configure repo-local Git identity (`user.name`/`user.email`), and whitelist the project directory in `safe.directory`. |
| Concurrent SQLite Access (`OrderDispatcher` + FastAPI) | **Issue:** Background daemon worker advancing `OrderQueue` statuses concurrently with API checkout requests can cause `sqlite3.OperationalError: database is locked`. **Solution:** Enable SQLite `PRAGMA journal_mode = WAL`, set connection `timeout=10.0`, open fresh per-operation connections via context manager, and serialize writes with `threading.RLock`. |
| Multiprocessing Safety Under FastAPI/Uvicorn | **Issue:** Using `fork` inside a multithreaded FastAPI process risks mutex deadlocks. **Solution:** Explicitly obtain `multiprocessing.get_context("spawn")` with top-level picklable worker functions in `backend/concurrency/analytics_parallel.py`. |

---

## Project Requirements

### USER REQUIREMENTS

- **UR-01 (Account Authentication):** Buyers and Manufacturer Admins can register, log in, view profile/wallet balance, and log out securely; guest carts merge seamlessly upon login.
- **UR-02 (Catalog Discovery & Filtering):** Buyers can search products by keyword, filter by nested category or maximum price, toggle Lightning Deals only, and sort results by best-selling, price, or rating.
- **UR-03 (Product Inspection & Reviews):** Buyers can open any product detail dialog, pick variants (size/color/edition), adjust quantity, toggle wishlist membership, and submit verified star ratings/reviews.
- **UR-04 (Gamified Coupon Vault):** Authenticated buyers can spin the interactive Coupon Wheel to earn coupons stored in their Coupon Vault and apply them to their active cart.
- **UR-05 (Cart Management with Undo/Redo):** Buyers can add, update quantity, or remove cart items per `(sku, variant)`, apply promo codes, and undo/redo cart mutations with visible history depth counters.
- **UR-06 (Polymorphic Checkout & Order Tracking):** Authenticated buyers can check out using Credit/Debit Card, Temu Wallet, or Cash on Delivery, receive an itemized receipt, and track live background order status progression.
- **UR-07 (Manufacturer Catalog & Order Administration):** Manufacturer Admins can create, update, or delete catalog products and inspect or advance customer orders.
- **UR-08 (Live SCD System Diagnostics):** Evaluators can open the 4-tab SCD System Monitor to run Lab 6 batch settlement fault-recovery demos, Lab 7 thread-vs-process benchmarks, inspect Lab 8 ADT internal structures, and review Lab 5/9 quality gate outputs.

### FUNCTIONAL REQUIREMENTS

- **FR-01 (Domain Money & Polymorphic Pricing):** All monetary calculations use integer cents via `Money` with currency checks, percentage discounts, and operator overloading (`+`, `-`, `*`, `<`, `<=`, `==`). `FlashDealProduct` overrides `effective_price()` and `discount_percent()` when the deal epoch has not expired.
- **FR-02 (Pure Functional Pricing & Catalog Pipeline):** `backend/domain/functional_pipeline.py` filters/ranks immutable `ProductSnapshot` tuples without mutating inputs, computes `PricingSummary` via `reduce()`, enforces free shipping above `$25.00` (unless `FREESHIP` coupon is active), flattens category trees recursively, and yields deal batches lazily.
- **FR-03 (Custom ADT Operations):**
  - `Stack` & `CartUndoRedoManager` manage immutable cart snapshot history (`record_state`, `undo`, `redo`, `undo_depth`, `redo_depth`).
  - `OrderQueue` provides thread-safe FIFO enqueue/dequeue backed by `collections.deque` and `threading.Lock`.
  - `SparseMatrix` stores user–item ratings in COO/CSR formats and computes row-wise `cosine_similarity()` to recommend top-K unrated products (falling back to top-rated/best-selling items on cold start).
- **FR-04 (Fault-Tolerant Exception Handling & Atomic Checkpoints):** Every domain/API failure maps to a `TemuAppError` subclass with structured JSON `{"error": {"code", "message", "details"}}`. Batch settlement writes atomic `.tmp` -> `os.replace()` JSON checkpoints (`PrimaryOrderProcessor`), and `RecoveryManager` resumes from `last_index + 1` using `processed_ids` verification to guarantee 0 duplicate and 0 lost records.
- **FR-05 (Threaded Order Fulfillment & Spawned Parallel Analytics):** `OrderDispatcher` spawns named daemon threads (`"Order-Dispatcher"`, `"Audit-Logger"`) to advance queued orders through `QUEUED -> PROCESSING -> PACKED -> SHIPPED`. `analytics_parallel` executes CPU-bound benchmarks across 2 threads vs. 2 spawned processes and verifies a `multiprocessing.Value('i', 0)` + `Lock` counter reaches exactly `200,000`.
- **FR-06 (RESTful API & SQLite Persistence):** FastAPI serves 25+ REST endpoints under `/api/*` backed by 10 parameterized SQLite tables (`users`, `categories`, `products`, `reviews`, `wishlists`, `coupons`, `user_coupons`, `orders`, `order_items`, `user_product_ratings`) seeded idempotently with 8 categories, 48 products, 6 wheel coupons, and demo accounts.

### SYSTEM REQUIREMENTS

- **SR-01 (Runtime Platform):** Python 3.13.x on Linux/macOS/Windows with isolated virtual environment (`temu-clone/.venv`).
- **SR-02 (Backend Stack):** FastAPI `0.115.6`, Uvicorn `0.34.0`, Pydantic `2.10.4`, Python standard library `sqlite3`, `threading`, `multiprocessing`, `hashlib`, `hmac`, `secrets`.
- **SR-03 (Security Hygiene):** Passwords hashed using PBKDF2-HMAC-SHA256 (120,000 iterations, 16-byte random hex salt); constant-time verification via `hmac.compare_digest`; session tokens signed with runtime-generated or environment-configured secret (zero hardcoded secrets); 100% parameterized SQL queries (`?`).
- **SR-04 (Code Quality & Verification):** `unittest` 100% pass rate, `flake8` exit `0` (`<= 79` chars/line), `pylint >= 9.50/10`, `mypy` 0 errors under `disallow_untyped_defs=true`, and `bandit` 0 Medium/High findings.
- **SR-05 (Startup & Shutdown):** Single-command launch (`.venv/bin/python run.py`) listening on `http://127.0.0.1:8000` with graceful lifespan startup/shutdown of `OrderDispatcher` threads.

### USER INTERFACE REQUIREMENTS

- **UIR-01 (Visual Identity):** Authentic Temu aesthetic featuring Temu Orange (`#FB7701`), Hover Orange (`#E06500`), Lightning Deal Crimson (`#E52E2E`), Factory Green (`#0D7A3F`), neutral canvas (`#F7F7F7`), and crisp white product cards (`#FFFFFF`).
- **UIR-02 (Responsive Grid):** 5-column product grid on desktop viewports (`>= 1100px`), adaptive intermediate columns on tablet, and 2-column compact grid on mobile viewports (`<= 767px`).
- **UIR-03 (Modal & Drawer Architecture):** Native HTML `<dialog>` elements for Product Detail (`#product-dialog`), Spin-the-Wheel (`#wheel-dialog`), Cart Drawer (`#cart-drawer`), Checkout (`#checkout-dialog`), Orders (`#orders-dialog`), Admin Portal (`#admin-dialog`), and SCD System Monitor (`#monitor-dialog`).
- **UIR-04 (DOM XSS Safety):** All dynamic API strings rendered exclusively via `document.createElement()` and `.textContent` (zero unsafe `innerHTML` interpolation).
- **UIR-05 (Accessibility & Zero External Dependencies):** Clear keyboard focus states, semantic labels, live countdown badges, and local SVG graphics in `frontend/assets/products/`.

### WORKFLOW AND ACTIVITIES

1. **Initialization Phase:** `run.py` creates `data/` and `data/checkpoints/`, invokes `DatabaseManager.initialize()`, seeds 8 categories / 48 products / 6 coupons / demo users if empty, and starts `OrderDispatcher` daemon threads.
2. **Buyer Shopping Flow:** User logs in (or browses as guest), filters catalog or opens Lightning Deals, spins the Coupon Wheel (`POST /api/coupons/spin`), inspects product details and adds variants to cart (`POST /api/cart/items`), tests Undo/Redo (`POST /api/cart/undo`, `POST /api/cart/redo`), applies coupon (`POST /api/cart/apply-coupon`), and completes checkout (`POST /api/orders/checkout`).
3. **Background Fulfillment Flow:** Checkout enqueues `order_id` into `OrderQueue`; `Order-Dispatcher` advances status periodically in SQLite while `Audit-Logger` records timestamped transitions.
4. **Admin & Diagnostics Flow:** Admin creates/updates products or advances orders manually; Instructor opens SCD System Monitor to trigger Lab 6 fault recovery (`fail_at_index=7`), Lab 7 IPC benchmark (`200,000`), and inspect Lab 8 ADT states.

### CHANGE MANAGEMENT

- All feature additions, bug fixes, and refactors are isolated to semantic Git feature branches (`feat/*`, `chore/*`) branched from `main`.
- Any schema, API contract, or UI element ID change must update `SPEC.md` contracts and pass the full `tests/` `unittest` suite plus `scripts/run_quality_checks.py` before `--no-ff` merging into `main`.
- Semantic commit prefixes (`feat`, `fix`, `test`, `docs`, `chore`, `refactor`) document every milestone chronologically.

### RISK MANAGEMENT

- Technical and schedule risks (SQLite locking, `vmhgfs-fuse` symlink limitations, multiprocessing deadlocks under Uvicorn, floating-point currency rounding, XSS injection, and static-analysis drift) are tracked continuously in the Lab 2 Risk Register (`docs/Lab02_Planning_Docs.md` and `deliverables/Lab02_Risk_Tracking.xlsx`).
- High-level mitigations include integer-cent `Money` arithmetic, `threading.RLock` + WAL mode, `spawn` multiprocessing context, `os.replace` atomic checkpointing, and automated pre-merge quality checks.

---

## High-Level Tech Architecture

```text
+-----------------------------------------------------------------------+
|  Frontend (frontend/) — Pure HTML5 / CSS3 / Vanilla ES Modules        |
|  Storefront | Coupon Wheel | Cart Drawer (Undo/Redo) | Admin | Monitor|
+----------------------------------+------------------------------------+
                                   | JSON REST (/api/*) + Static Assets
+----------------------------------v------------------------------------+
|  FastAPI Application & Routers (backend/api/) + Lab 6 Error Handler   |
|  auth | products | wishlist | cart | coupons | orders | admin | diag  |
+--+-------------+-------------+--------------+--------------+----------+
   |             |             |              |              |
   v             v             v              v              v
[Lab 3]       [Lab 4]       [Lab 8]        [Lab 6]        [Lab 7]
OOP Domain    Functional    Custom ADTs    Resilience     Concurrency
Money, Users  Pipeline      Stack/Undo     Exceptions     OrderDispatcher
Products      map/filter/   OrderQueue     Retry +        (Daemon Threads)
Payments      reduce        SparseMatrix   3-File Batch   Spawned Process
Order         Recursion     (COO/CSR)      Checkpoints    Benchmark & IPC
+--+-------------+-------------+--------------+--------------+----------+
   |                                          |
   v                                          v
SQLite WAL DB (data/temu_clone.db)     JSON Checkpoints (data/checkpoints/)
```

---

## Maintenance & Support

- **Database & Seeding Maintenance:** `DatabaseManager` uses idempotent `INSERT OR IGNORE` seeding; deleting `data/temu_clone.db` cleanly regenerates the full 48-product dataset on next startup.
- **Automated Quality & Regression Harness:** Running `.venv/bin/python scripts/run_quality_checks.py` executes `unittest`, `flake8`, `pylint`, `mypy`, and `bandit` and writes fresh timestamped reports to `docs/quality_reports/`.
- **Deliverables Synchronization:** Running `.venv/bin/python scripts/generate_deliverables.py` regenerates all `.docx` and `.xlsx` files in `deliverables/` directly from validated project data.
- **Checkpoint Cleanup:** Atomic temporary files (`*.tmp`) are cleaned up on `os.replace()` completion and excluded via `.gitignore`.

---

## User Testing & Evaluation

### TEST #1
- **Objective:** Verify end-to-end Buyer Storefront discovery, Coupon Wheel gamification, Cart Undo/Redo, and Polymorphic Checkout.
- **Users:** Solo Evaluator acting as Demo Buyer (`buyer@temu-demo.local`).
- **Tasks:**
  1. Click `#demo-buyer-btn` to sign in and verify `$500.00` Temu Wallet balance.
  2. Open `#open-wheel-btn`, spin `#spin-wheel-btn`, and apply the won coupon to the cart.
  3. Open a product card, switch variants (`#pd-variants`), add 2 units to cart (`#pd-add-cart-btn`), add a second product, click `#cart-undo-btn` and `#cart-redo-btn` verifying history badge updates.
  4. Proceed to `#open-checkout-btn`, select `Temu Wallet`, place order (`#place-order-btn`), and verify wallet balance decreases atomically and order status progresses from `QUEUED` toward `SHIPPED`.

### TEST #2
- **Objective:** Verify Manufacturer / Admin catalog management and manual order lifecycle advancement.
- **Users:** Solo Evaluator acting as Manufacturer Admin (`admin@temu-demo.local`).
- **Tasks:**
  1. Click `#demo-admin-btn` and open `#open-admin-btn`.
  2. Submit `#admin-product-form` to add a new factory-direct product and confirm it appears immediately in `#catalog-grid` with a valid local SVG image.
  3. Locate an active order in `#admin-orders-table` and click Advance Status to verify deterministic state transition up to `DELIVERED`.

### TEST #3
- **Objective:** Verify live Lab 6 Fault Tolerance, Lab 7 Multiprocessing IPC, Lab 8 ADT inspection, and Lab 5/9 Quality Gates in the SCD System Monitor.
- **Users:** Course Instructor / Lab Evaluator.
- **Tasks:**
  1. Open `#open-monitor-btn` -> **Lab 6** tab, set `#fault-index-input` to `7`, click `#run-fault-demo-btn`, and verify `total_orders=20`, `processed_count=20`, `duplicate_count=0`, `lost_count=0`.
  2. Switch to **Lab 7** tab, click `#run-benchmark-btn`, and verify exact `shared_counter=200000` across 2 spawned processes plus thread-vs-process timings.
  3. Switch to **Lab 8** tab, click `#refresh-adts-btn`, and inspect live `Stack` undo/redo depth, `OrderQueue` snapshot, and `SparseMatrix` CSR/density metrics.
  4. Switch to **Quality Gates** tab and confirm all 5 automated gates pass (`unittest` OK, `flake8` 0, `pylint >= 9.50`, `mypy` 0, `bandit` 0 Medium/High).

### TEST #4 (Signature Twist — Group-Buy Factory Drops / "Squad Deals")
- **Objective:** Verify the signature twist feature enabling buyers to team up in live Factory Squad Drops, unlock tiered wholesale discounts (`3 -> -15%`, `5 -> -25%`, `10 -> -40%`), prevent slot overselling under concurrent threads, and lock wholesale pricing into the Shopping Cart.
- **Users:** Demo Buyer (`buyer@temu-demo.local`) & CSE-301 Instructor.
- **Tasks:**
  1. Open `#open-squad-btn` (or click a card in `#squad-drops-section`) to enter `#squad-dialog`.
  2. Click `#squad-join-btn` to reserve a thread-safe slot (verifying duplicate joins return HTTP `409` `SQUAD_DROP_ERROR`).
  3. Click `#squad-sim-wave-btn` to spawn a Lab 7 daemon thread simulating teammates joining live, watching the native `<progress>` bar fill to `10/10` and unlocking `-40% Factory Wholesale`.
  4. Click `#squad-claim-cart-btn` to add the locked wholesale item into `#cart-drawer` showing `Squad Wholesale Savings` in Lab 4's `PricingSummary` and full Lab 8 Undo/Redo support.

---

## Sign-Offs

| Signature: | `[Student Name]` | Date: | `12/15/2026` |
| :--- | :--- | :--- | :--- |
| **Print Name:** | `[Student Name]` (`[Student ID]`) | | |
| **Role:** | Project Lead & Full-Stack Developer | | |

| Signature: | `______________________` | Date: | `12/15/2026` |
| :--- | :--- | :--- | :--- |
| **Print Name:** | Course Instructor — CSE-301 | | |
| **Role:** | Faculty Evaluator, UIT University | | |

---

## Appendixes

### REFERENCES

| DOC NAME/VERSION | DESCRIPTION | LOCATION |
| :--- | :--- | :--- |
| `Lab1 - Requirements-Gathering-Template.docx` (v1.0) | Official UIT University CSE-301 Lab 1 Requirements Gathering Template | `../Lab 1/Lab1 - Requirements-Gathering-Template.docx` |
| `Application by Code generator or AI.pdf` (v1.0) | Course project rubric & Application #29 ("Temu") assignment specification | `../Application by Code generator or AI.pdf` |
| `Lab02_Planning_Docs.md` (v1.0) | Team Charter, Progress Report, Gantt Schedule, and 10-Item Risk Register | `docs/Lab02_Planning_Docs.md` |
| `Lab03_UML_Class_Diagram.md` (v1.0) | Mermaid UML class diagram and Lab 3 parameter/return-type tables | `docs/Lab03_UML_Class_Diagram.md` |
| `PROMPT_ENGINEERING_REPORT.md` (v1.1) | 9-Phase AI Prompt Engineering Report (including Group-Buy Factory Drops twist) with quality reports & screenshots | `docs/PROMPT_ENGINEERING_REPORT.md` |
