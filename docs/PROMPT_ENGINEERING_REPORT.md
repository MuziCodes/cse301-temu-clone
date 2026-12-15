# Multi-Prompt Engineering & Software Construction Report

**Course:** CSE-301 Software Construction and Development — Fall 2026  
**Institution:** Department of Computer Science, UIT University  
**Assignment:** Project Assignment — Application #29: **Temu** (*"A rapidly growing e-commerce app offering deeply discounted consumer goods directly from manufacturers"*)  
**Student Name:** `[Student Name]`  
**Student ID:** `[Student ID]`  
**Release Tag:** `v1.1.0`  
**Report Date:** December 16, 2026  

---

## 1. Executive Summary

This report documents the end-to-end construction of **Temu Direct (`temu-clone`)**, a production-structured, 100% offline-resilient clone of **Temu (Assignment Application #29)** enhanced with an original signature twist—**Group-Buy Factory Drops ("Squad Deals")**—built for **CSE-301 Software Construction and Development**. Rather than generating unguarded monolithic code from a single ad-hoc prompt, the application was engineered through a **9-phase Multi-Prompt Engineering Methodology**, with each phase isolated to its own semantic Lab 11 Git feature branch and governed by explicit software engineering constraints.

The resulting codebase comprises **46 Python source/script files (7,965 LOC)**, **8 `unittest` test modules (57 tests)**, and a **Pure HTML5 / CSS3 / Vanilla ES-Module frontend** with locally bundled SVG product illustrations—requiring zero Node.js build steps and zero external CDN requests during live evaluation.

### Verified Quality & Runtime Outcomes

| Verification Gate | Command / Mechanism | Verified Result | Threshold |
| :--- | :--- | :--- | :--- |
| **TDD & API Suite (Lab 9)** | `.venv/bin/python -m unittest discover -s tests -v` | **57 passed, 0 failed, 0 errors, 0 skipped** | 100% Pass (`OK`) |
| **PEP 8 Style (Lab 5)** | `.venv/bin/flake8 backend tests run.py scripts` | **0 issues** (`exit_code = 0`, max 79 chars/line) | 0 Issues |
| **Design & Maintainability (Lab 5)** | `.venv/bin/pylint backend run.py scripts` | **9.98 / 10.00** | `>= 9.50 / 10.00` |
| **Strict Static Typing (Lab 5)** | `.venv/bin/mypy backend run.py scripts` | **0 errors** across **46 source files** | 0 Type Errors |
| **Security SAST (Lab 5)** | `.venv/bin/bandit -r backend run.py scripts` | **0 issues** (`0` High, `0` Medium, `0` Low across 7,965 LOC) | 0 Medium/High |
| **Live Browser E2E (Lab 10)** | Brave Browser @ `http://127.0.0.1:8000` | **All core + Squad Drops flows verified** (Desktop + Mobile) | Zero console/image errors |

---

## 2. Complete CSE-301 Labs 1–11 Traceability Matrix

Every laboratory module from CSE-301 maps directly to concrete code modules, automated tests, live UI controls, and UIT submission documents:

| Lab | Course Topic | Code & Documentation Artifacts | Live Demonstration Path |
| :--- | :--- | :--- | :--- |
| **Lab 1** | Requirements Gathering & Elicitation | `docs/Lab01_Requirements_Gathering.md`, `deliverables/Lab01_Requirements_Gathering.docx` | Mirrors UIT's `Lab1 - Requirements-Gathering-Template.docx` (Stakeholders, User/Functional/System/UI Requirements, Constraints, Acceptance Tests #1–#3). |
| **Lab 2** | Project Analysis, Planning & Risk Tracking | `docs/Lab02_Planning_Docs.md`, `deliverables/Lab02_Team_Charter.docx`, `Lab02_Progress_Report.docx`, `Lab02_Risk_Tracking.xlsx` | Complete Team Charter, Progress Report, 8-Phase Gantt Schedule, and 10-item Risk Register matching UIT's Excel sheets. |
| **Lab 3** | Procedural & OOP Paradigms | `backend/domain/` (`money.py`, `users.py`, `products.py`, `payment.py`, `orders.py`), `docs/Lab03_UML_Class_Diagram.md` | Private encapsulation (`__base_price`, `__balance`, `__password_hash`), `ABC` (`AbstractUser`, `PaymentProcessor`), polymorphism (`FlashDealProduct`, Card/Wallet/COD), operator overloading (`Money`), composition (`Order`), aggregation (`CategoryNode`). |
| **Lab 4** | Functional Programming | `backend/domain/functional_pipeline.py`, `tests/test_functional_pipeline.py` | Frozen `@dataclass(frozen=True)` DTOs, `compose()`, HOF predicate builders, `map`/`filter`/`reduce` catalog & checkout pipelines, recursive `flatten_category_tree()`, lazy generator `stream_lightning_deals()`. |
| **Lab 5** | Code Quality, Refactoring & Static Analysis | `.flake8`, `.pylintrc`, `pyproject.toml`, `scripts/run_quality_checks.py`, `docs/quality_reports/*` | Automated 5-gate runner producing saved reports (`flake8` 0, `pylint` 9.98/10, `mypy` 0, `bandit` 0) and before/after refactoring log. |
| **Lab 6** | Fault Tolerance & Exception Handling | `backend/resilience/` (`exceptions.py`, `retry.py`, `primary_processor.py`, `recovery_manager.py`, `settlement_controller.py`) | `TemuAppError` HTTP mapping, `execute_with_retry()` (`try`/`except`/`else`/`finally`), and 3-file atomic JSON checkpoint batch settlement in **SCD Monitor -> Lab 6 Fault Recovery** (`20/20` settled, `0` duplicates, `0` lost). |
| **Lab 7** | Concurrent Programming | `backend/concurrency/` (`order_worker.py`, `analytics_parallel.py`), `tests/test_concurrency.py` | Named daemon threads (`Order-Dispatcher`, `Audit-Logger`) advancing order status; `spawn` multiprocessing parallel catalog scorer & live Thread-vs-Process benchmark with `Value`+`Lock` reaching exact `200,000` in **SCD Monitor -> Lab 7 Concurrency**. |
| **Lab 8** | Abstract Data Types (ADTs) | `backend/adt/` (`stack_adt.py`, `queue_adt.py`, `sparse_matrix_adt.py`), `backend/domain/cart.py` | Explicit Creator/Producer/Observer/Mutator ADTs: Two-Stack `CartUndoRedoManager` (live Undo/Redo in Cart), FIFO `OrderQueue`, and COO/CSR `SparseMatrix` cosine-similarity recommendations in **SCD Monitor -> Lab 8 Custom ADTs**. |
| **Lab 9** | TDD & Unit Testing | `tests/` (`test_domain_oop.py`, `test_shopping_cart_tdd.py`, `test_functional_pipeline.py`, `test_adts.py`, `test_fault_tolerance.py`, `test_concurrency.py`, `test_api_integration.py`) | Red -> Green -> Refactor `unittest` suite (50/50 tests passing), including Lab 9 Task 4 `ShoppingCart` rules and FastAPI `TestClient` integration tests. |
| **Lab 10** | GUI Development using AI | `frontend/` (`index.html`, `styles/`, `js/`, `assets/products/`), `docs/screenshots/*.png` | Pure HTML5/CSS3/Vanilla ES-Module Temu storefront, native `<dialog>` Spin-the-Wheel Coupon Vault, Cart Drawer with Undo/Redo, Checkout, Admin Portal, and SCD System Monitor. |
| **Lab 11** | Git & GitHub Workflow | Standalone `.git` repo (`main` + 9 feature branches + `--no-ff` merges + `v1.0.0` / `v1.1.0`), `README.md` | One feature branch per prompt phase merged sequentially into `main` and tagged `v1.1.0`. |
| **Signature Twist** | Group-Buy Factory Drops ("Squad Deals") | `backend/domain/group_buy.py`, `backend/db/group_buy_repo.py`, `backend/concurrency/squad_simulator.py`, `backend/api/group_buy.py`, `frontend/js/squad_drops.js`, `tests/test_group_buy_tdd.py` | Buyers team up in live rooms (`3 -> -15%`, `5 -> -25%`, `10 -> -40% Wholesale`), simulate Lab 7 teammate waves under per-drop `RLock`, and lock wholesale pricing straight into Cart. |

---

## 3. Multi-Prompt Engineering Methodology (9-Phase Construction Log)

In strict compliance with the assignment mandate (*"replicate it using GEN-AI or a code generator by using the best and multiple prompts; make sure to restrict AI to use best software development practices"*), development was partitioned into **9 sequential prompt phases** (8 core replication phases + Phase 9 Signature Twist). Every prompt explicitly encoded architectural boundaries, static-analysis constraints, security invariants, and verification gates before any code was accepted.

### Phase 1 — Project Foundation, Requirements & Planning (`feat/project-foundation-docs`)

- **Git Branch:** `feat/project-foundation-docs`
- **Target Labs:** Lab 1 (Requirements), Lab 2 (Planning, Charter, Risk), Lab 11 (Git Init)
- **Verbatim Prompt:**
  > *"Initialize the standalone `./temu-clone/` workspace without touching existing `Lab 1`–`Lab 11` directories or the assignment PDF. Configure an isolated Python 3.13 virtual environment (`.venv`), lock runtime and quality-gate dependencies (`fastapi`, `uvicorn`, `pydantic`, `httpx`, `flake8`, `pylint`, `mypy`, `bandit`, `python-docx`, `openpyxl`), and preserve strict linter rules (`.flake8` 79-char max line length, `.pylintrc` max 8 args, `pyproject.toml` strict `mypy` `disallow_untyped_defs=true`). Initialize a standalone Git repository (`main`) and create package `__init__.py` scaffolds plus `docs/Lab01_Requirements_Gathering.md` and `docs/Lab02_Planning_Docs.md` matching UIT University's Lab 1 and Lab 2 templates 1:1."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Strict workspace isolation (`temu-clone/` only; zero edits to UIT `Lab 1`–`Lab 11` folders).
  - Static-analysis rules locked *before* writing feature code (79-char PEP 8, strict `mypy`, Bandit exclusions limited to test asserts).
  - Non-interactive, reproducible `.venv` handling host `vmhgfs-fuse` symlink restrictions via copy mode.
- **Engineering Rationale:** Locking quality configs and requirements upfront prevented scope creep, eliminated line-length/typing retrofits later, and established clear stakeholder and risk baselines before implementation.
- **Files Produced:** `.gitignore`, `requirements.txt`, `requirements-dev.txt`, `.flake8`, `.pylintrc`, `pyproject.toml`, package `__init__.py` files (`backend/`, `tests/`, `scripts/`), `docs/Lab01_Requirements_Gathering.md`, `docs/Lab02_Planning_Docs.md`.
- **Verification Evidence:** Python `3.13.5` `.venv` operational with all 10 packages importable; standalone Git repo initialized on `main`; all UIT Lab 1 and Lab 2 template sections and 10 risk entries cross-checked.

---

### Phase 2 — OOP Domain Core & UML Architecture (`feat/domain-oop-core`)

- **Git Branch:** `feat/domain-oop-core`
- **Target Labs:** Lab 3 (OOP & UML), Lab 9 (TDD Unit Tests)
- **Verbatim Prompt:**
  > *"Implement the Lab 3 OOP domain core under `backend/domain/` (`money.py`, `users.py`, `products.py`, `payment.py`, `orders.py`) alongside `docs/Lab03_UML_Class_Diagram.md` and `tests/test_domain_oop.py`. Enforce: (1) integer-cent `Money` value object with operator overloading (`+`, `-`, `*`, `<`, `<=`, `==`, `__str__`) and currency validation; (2) `AbstractUser(ABC)` with name-mangled `__password_hash`/`__salt` verified via `hashlib.pbkdf2_hmac` + `hmac.compare_digest`, subclassed by `BuyerUser` and `ManufacturerAdminUser`; (3) `Product` with encapsulated `__base_price` and `FlashDealProduct` overriding `effective_price()`; (4) `CategoryNode` recursive aggregation; (5) `PaymentProcessor(ABC)` with polymorphic `CardPaymentProcessor` (Luhn check), `TemuWalletProcessor`, and `CashOnDeliveryProcessor`; (6) `Order` composing immutable `OrderLineItem` tuples. Keep every constructor `<= 8` parameters using `@dataclass(frozen=True)` spec objects, full PEP 484 type annotations, and `<= 79` chars/line."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Parameter Object Pattern (`ProductSpec`, `FlashDealSpec`, `OrderSpec`) to respect `.pylintrc` `max-args = 8`.
  - No floating-point currency math anywhere; integer cents only.
  - Zero circular imports (`users.py` uses stdlib `hashlib`/`hmac` directly rather than importing `backend/db/`).
- **Engineering Rationale:** Establishing a pure, framework-agnostic domain layer decoupled business rules (Luhn validation, flash deal expiry, wallet debit bounds, order state transitions) from FastAPI and SQLite.
- **Files Produced:** `backend/domain/money.py`, `backend/domain/users.py`, `backend/domain/products.py`, `backend/domain/payment.py`, `backend/domain/orders.py`, `docs/Lab03_UML_Class_Diagram.md`, `tests/test_domain_oop.py`.
- **Verification Evidence:** `unittest` (`test_domain_oop.py`) passed **17/17 tests**; `flake8` 0 issues; `mypy` 0 errors.

---

### Phase 3 — Pure Functional Pricing & Catalog Pipeline (`feat/functional-pricing-pipeline`)

- **Git Branch:** `feat/functional-pricing-pipeline`
- **Target Labs:** Lab 4 (Functional Programming), Lab 9 (TDD)
- **Verbatim Prompt:**
  > *"Implement Lab 4's pure functional programming module in `backend/domain/functional_pipeline.py` and verify it with `tests/test_functional_pipeline.py`. Enforce: zero mutation of input sequences, zero global mutable state, `@dataclass(frozen=True)` immutable DTOs (`ProductSnapshot`, `CouponRule`, `CartLineSnapshot`, `PricingSummary`), higher-order predicate builders (`compose`, `build_price_filter`, `build_category_filter`, `build_query_filter`), `map`/`filter`/`reduce` pipelines (`filter_and_rank_catalog`, `compute_checkout_summary` with `$25.00` free-shipping threshold and coupon rules), recursive `flatten_category_tree` with explicit base cases, and lazy `stream_lightning_deals` generator (`yield`). Pass `flake8`, `mypy`, and `pylint` cleanly."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Strict immutability (`frozen=True` dataclasses, tuple outputs instead of mutating lists).
  - Referential transparency: repeated calls with identical inputs produce identical outputs with zero side effects.
  - Explicit recursion base case handling both mapping nodes and sequences of child nodes.
- **Engineering Rationale:** Keeping catalog filtering, ranking, and checkout pricing purely functional allows both the REST API and unit tests to evaluate discounts and shipping deterministically without database side effects.
- **Files Produced:** `backend/domain/functional_pipeline.py`, `tests/test_functional_pipeline.py`.
- **Verification Evidence:** `unittest` (`test_functional_pipeline.py`) passed **6/6 tests** verifying input non-mutation, `compose()`, `reduce()` pricing math, recursive tree flattening, and lazy generator yielding.

---

### Phase 4 — Custom ADTs, Cart Undo/Redo & Concurrency Engine (`feat/custom-adts-and-concurrency`)

- **Git Branch:** `feat/custom-adts-and-concurrency`
- **Target Labs:** Lab 8 (Custom ADTs), Lab 7 (Concurrency), Lab 9 (TDD)
- **Verbatim Prompt:**
  > *"Implement Lab 8 custom ADTs under `backend/adt/` (`stack_adt.py`, `queue_adt.py`, `sparse_matrix_adt.py`), `ShoppingCart` in `backend/domain/cart.py`, and Lab 7 concurrency modules under `backend/concurrency/` (`order_worker.py`, `analytics_parallel.py`) with unit tests (`tests/test_adts.py`, `tests/test_shopping_cart_tdd.py`, `tests/test_concurrency.py`). Explicitly document Creator, Producer, Observer, and Mutator operations in every ADT docstring. Key cart entries by `f'{sku_or_name}::{variant}'` and wire `CartUndoRedoManager` two-stack Undo/Redo plus `__len__`/`__add__`. Decouple `OrderDispatcher` from SQLite using an `OrderStoreProtocol(Protocol)`, use named daemon threads (`Order-Dispatcher`, `Audit-Logger`) with `threading.Lock` and `threading.Event`, and enforce `multiprocessing.get_context('spawn')` with top-level picklable workers and `ctx.Value('i', 0)` + `ctx.Lock()` reaching exact `200,000`."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Formal ADT operation classification (Creator / Producer / Observer / Mutator) in docstrings and tests.
  - Dependency Inversion (`OrderStoreProtocol`) preventing circular imports between `concurrency/` and `db/`.
  - Mandatory `spawn` multiprocessing context (never `fork`) to avoid mutex deadlocks inside multi-threaded Uvicorn servers.
- **Engineering Rationale:** Combining `CartUndoRedoManager` with `ShoppingCart`, `OrderQueue` with `OrderDispatcher`, and `SparseMatrix` (COO/CSR + cosine similarity) with catalog recommendations turns textbook data structures into live product features.
- **Files Produced:** `backend/adt/stack_adt.py`, `backend/adt/queue_adt.py`, `backend/adt/sparse_matrix_adt.py`, `backend/domain/cart.py`, `backend/concurrency/order_worker.py`, `backend/concurrency/analytics_parallel.py`, `tests/test_adts.py`, `tests/test_shopping_cart_tdd.py`, `tests/test_concurrency.py`.
- **Verification Evidence:** **13/13 tests** passed across `test_adts.py` (5), `test_shopping_cart_tdd.py` (5), and `test_concurrency.py` (3), verifying FIFO order progression and exact `200,000` IPC shared counter accuracy.

---

### Phase 5 — Fault Tolerance, Retry & Atomic Checkpoint Recovery (`feat/fault-tolerance-recovery`)

- **Git Branch:** `feat/fault-tolerance-recovery`
- **Target Labs:** Lab 6 (Fault Tolerance & Exception Handling), Lab 9 (TDD)
- **Verbatim Prompt:**
  > *"Implement Lab 6 fault-tolerance modules under `backend/resilience/` (`exceptions.py`, `retry.py`, `primary_processor.py`, `recovery_manager.py`, `settlement_controller.py`) and `tests/test_fault_tolerance.py`. Build a `TemuAppError` exception hierarchy mapping domain errors to HTTP status codes, implement `execute_with_retry` using `try`/`except`/`else`/`finally` with fallback support, and implement Lab 6 Task 3's 3-file batch settlement architecture: `PrimaryOrderProcessor` writing atomic `.tmp` + `os.fsync` + `os.replace` JSON checkpoints, `RecoveryManager` resuming from `last_index + 1` with `processed_ids` deduplication, and `SettlementController` clearing stale target checkpoints at fresh run start so repeated demos yield exact `20/20` settled, `0` duplicates, `0` lost."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Never use bare `except:`; catch specific exception classes only.
  - Atomic filesystem checkpoint updates (`NamedTemporaryFile` + `os.fsync` + `os.replace`) so crashes never corrupt JSON state.
  - Idempotency verification via `processed_ids` tracking to guarantee zero duplicate charges.
- **Engineering Rationale:** Atomic checkpointing ensures that even if a mid-batch settlement crash occurs at index 7 of 20, `RecoveryManager` resumes cleanly at index 7 without double-settling orders `0..6`.
- **Files Produced:** `backend/resilience/exceptions.py`, `backend/resilience/retry.py`, `backend/resilience/primary_processor.py`, `backend/resilience/recovery_manager.py`, `backend/resilience/settlement_controller.py`, `tests/test_fault_tolerance.py`.
- **Verification Evidence:** **5/5 tests** in `test_fault_tolerance.py` passed, confirming exception HTTP codes, retry exhaustion fallback, partial checkpoint resumption, and end-to-end 20-order zero-duplicate recovery.

---

### Phase 6 — TDD Integration Tests, SQLite Persistence & FastAPI REST Layer (`feat/tdd-sqlite-fastapi`)

- **Git Branch:** `feat/tdd-sqlite-fastapi`
- **Target Labs:** Lab 9 (TDD API Integration), Lab 5 (Security/Quality), Lab 6 (DB Transactions)
- **Verbatim Prompt:**
  > *"Write `tests/test_api_integration.py` first following TDD, then implement `backend/db/` (`security.py`, `database.py`, `seed_data.py`), `backend/api/` (`deps.py`, `schemas.py`, `auth.py`, `products.py`, `wishlist.py`, `cart.py`, `coupons.py`, `orders.py`, `admin.py`, `diagnostics.py`, `app.py`), and `run.py`. Enforce: 100% parameterized SQLite queries (`?`) with `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`, and `threading.RLock`; PBKDF2-HMAC-SHA256 (120,000 rounds) + `secrets` CSPRNG (zero `import random`); environment/runtime-generated signing keys (zero hardcoded secrets for Bandit); guest-to-user cart merge on login; server-side Lab 4 pricing recomputation on checkout; atomic wallet & stock updates; and graceful FastAPI `lifespan` worker startup/shutdown."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Zero `import random` (Bandit `B311`); Spin-the-Wheel uses `secrets.randbelow`.
  - Zero hardcoded secrets (Bandit `B105`/`B106`); `TokenService` reads `TEMU_SESSION_SECRET` or generates an ephemeral `secrets.token_urlsafe(32)` key.
  - Zero SQL string interpolation (Bandit `B608`); 100% parameterized `?` queries inside `RLock`-guarded context managers.
  - Server-authoritative checkout pricing (client-submitted totals are never trusted).
- **Engineering Rationale:** Combining SQLite WAL mode with `threading.RLock` prevents `database is locked` errors between concurrent HTTP requests and `OrderDispatcher` background transitions.
- **Files Produced:** `backend/db/*` (3 modules), `backend/api/*` (11 modules), `run.py`, `tests/test_api_integration.py`.
- **Verification Evidence:** **9/9 integration tests** passed in `test_api_integration.py` (bringing total suite to **50/50 tests**); `bandit` reported **0 issues** across all persistence and API routes.

---

### Phase 7 — Offline-Safe Temu Web UI & Bundled Assets (`feat/temu-web-ui`)

- **Git Branch:** `feat/temu-web-ui`
- **Target Labs:** Lab 10 (GUI Development using AI)
- **Verbatim Prompt:**
  > *"Build the Pure HTML5 / CSS3 / Vanilla ES-Module frontend under `frontend/` (`index.html`, `styles/tokens.css`, `layout.css`, `components.css`, `js/api.js`, `state.js`, `storefront.js`, `wheel.js`, `cart_checkout.js`, `admin.js`, `monitor.js`, `main.js`) plus locally bundled SVG artwork under `frontend/assets/products/`. Apply Temu visual tokens (`#FB7701` orange, `#E52E2E` lightning red, `#0D7A3F` factory green, `#F7F7F7` canvas, `#FFFFFF` cards), responsive 5-column desktop / 2-column mobile grid, native `<dialog>` modals/drawers, strict safe DOM rendering (`document.createElement` + `.textContent`—zero unsafe `innerHTML`), and deterministic interactive IDs for every flow including Spin-the-Wheel, Cart Undo/Redo, Checkout, Admin Portal, and the 4-tab SCD System Monitor."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Zero external CDN fonts, scripts, stylesheets, or remote images (100% offline-resilient).
  - Strict DOM XSS protection: zero `innerHTML` with dynamic API strings; every label, review, title, and diagnostic row is attached via `.textContent`.
  - Native accessible `<dialog>` semantics with keyboard Escape support and clear focus rings.
- **Engineering Rationale:** Eliminating bundlers (`webpack`/`vite`) and remote CDNs guarantees that `.venv/bin/python run.py` starts instantaneously on any offline classroom machine while preserving modern ES-module modularity.
- **Files Produced:** `frontend/index.html`, 3 CSS files, 8 ES-module JS files, 9 local SVG illustrations (`hero.svg` + 8 category product SVGs).
- **Verification Evidence:** Live Brave Browser verification at `1440x900` desktop and `390x844` mobile confirmed zero console errors, zero failed network/image requests, responsive 5-col/2-col grids, and full interactive coverage.

---

### Phase 8 — Static Analysis, Refactoring, Visual Proof & Release (`chore/static-analysis-refactor`)

- **Git Branch:** `chore/static-analysis-refactor`
- **Target Labs:** Lab 5 (Quality Gates & Refactoring), Lab 10 (Screenshots), Lab 11 (Merge & Tag `v1.0.0`), Course Submission Deliverables
- **Verbatim Prompt:**
  > *"Implement `scripts/run_quality_checks.py` and `scripts/generate_deliverables.py`, run all 5 automated quality gates (`flake8`, `pylint`, `mypy`, `bandit`, `unittest`) writing raw reports and `summary.json` under `docs/quality_reports/`, document before/after refactorings in `refactoring_summary.md`, verify every UI flow live in Brave Browser capturing 8 desktop & mobile PNGs into `docs/screenshots/`, generate all 5 UIT-aligned Office deliverables in `deliverables/`, finalize `docs/PROMPT_ENGINEERING_REPORT.md` and `README.md`, merge all 8 branches sequentially into `main` via `--no-ff`, and tag `v1.0.0`."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Every script (`run_quality_checks.py`, `generate_deliverables.py`) must itself satisfy `.flake8`, `.pylintrc`, `mypy`, and `bandit`.
  - Safe subprocess invocation (`shell=False`, explicit argument lists, zero untrusted inputs).
  - Automated self-verification of generated `.docx` and `.xlsx` files after creation.
- **Engineering Rationale:** Automating quality gates and deliverable generation ensures documentation, test counts, static analysis metrics, and screenshots remain provably synchronized with the exact released codebase.
- **Files Produced:** `scripts/run_quality_checks.py`, `scripts/generate_deliverables.py`, `docs/quality_reports/*`, `docs/screenshots/*.png`, `docs/PROMPT_ENGINEERING_REPORT.md`, `README.md`, `deliverables/*`.
- **Verification Evidence:** All 5 quality gates passed (`unittest` 50/50, `flake8` 0, `pylint` 9.98/10, `mypy` 0 errors across 41 files, `bandit` 0 issues across 5,608 LOC); all 5 Office deliverables verified loadable; live browser flows captured in 8 PNGs.

---

### Phase 9 — Signature Twist: Group-Buy Factory Drops ("Squad Deals") (`feat/group-buy-squad-drops`)

- **Git Branch:** `feat/group-buy-squad-drops`
- **Target Labs:** Signature Differentiation Twist spanning Labs 3 (OOP), 4 (FP), 5 (Quality), 6 (`SquadDropError`), 7 (Per-Drop `RLock` + Daemon Wave Simulator), 8 (Cart Undo/Redo Integration), 9 (Barrier Stress & API TDD), 10 (Modern Web Guidance UI), 11 (`v1.1.0`)
- **Verbatim Prompt:**
  > *"Add a signature Temu differentiation twist—Group-Buy Factory Drops ('Squad Deals')—on branch `feat/group-buy-squad-drops` so buyers team up in live rooms to unlock tiered wholesale discounts (`3 buyers = -15% Bronze Squad`, `5 buyers = -25% Silver Squad`, `10 buyers = -40% Factory Wholesale`). Implement: (1) `backend/domain/group_buy.py` (`GroupBuyCampaign`, `SquadDropSpec`, `SquadMember`) with private encapsulation and `SquadDropError` (HTTP `409`); (2) pure functional `evaluate_squad_tier` and `apply_squad_discount_cents` plus `squad_savings_cents` in `PricingSummary`; (3) dedicated `GroupBuyRepository` in `backend/db/group_buy_repo.py` keeping `database.py` cohesive and auto-seeding 6 active drops; (4) `SquadDropCoordinator` in `backend/concurrency/squad_simulator.py` using per-drop `threading.RLock` and named daemon wave threads; (5) `/api/squad-drops` router claiming locked wholesale prices directly into `ShoppingCart`; (6) Squad Drops storefront strip + interactive `<dialog id='squad-dialog'>` with styled native `<progress>` bars following Modern Web Guidance; (7) `tests/test_group_buy_tdd.py` with a 10-thread `threading.Barrier` oversell stress test; and (8) updated docs, screenshots, deliverables, and tag `v1.1.0`."*
- **Explicit AI Best-Practice Restrictions Enforced:**
  - Dedicated `GroupBuyRepository` module (Single Responsibility Principle) instead of bloating `database.py`.
  - Per-drop `threading.RLock` + atomic SQLite `PRIMARY KEY (drop_id, member_id)` preventing overselling or double joins under real multi-threaded contention.
  - Zero `assert` statements in production `backend/` code (Bandit `B101` clean), zero `import random` (`secrets.randbelow`), and separate vendor pseudo-element CSS rules (`::-webkit-progress-value`, `::-moz-progress-bar`) per Modern Web Guidance.
- **Engineering Rationale:** Differentiates the project beyond a basic Temu clone by turning Temu's factory-direct value proposition into an interactive crowd-pricing wholesale engine that live-demonstrates OOP, pure FP, concurrency locking, exception handling, and TDD in one 60-second classroom showcase.
- **Files Produced:** `backend/domain/group_buy.py`, `backend/db/group_buy_repo.py`, `backend/concurrency/squad_simulator.py`, `backend/api/group_buy.py`, `frontend/js/squad_drops.js`, `tests/test_group_buy_tdd.py`, `docs/screenshots/desktop_squad_drops.png`, plus integration hooks across `functional_pipeline.py`, `exceptions.py`, `cart.py`, `app.py`, `diagnostics.py`, `index.html`, and `components.css`.
- **Verification Evidence:** **7 new TDD tests** (including 10-thread barrier stress test confirming exact `5/5` slots & `0` oversells) brought the suite to **57/57 passing**; `flake8` 0, `pylint` 9.98/10, `mypy` 0 across 46 files, `bandit` 0 across 7,965 LOC; live Brave walkthrough verified `7/10 -> 10/10` `-40% Factory Wholesale ($4.79)` claimed into Cart with `Squad Wholesale Savings: -$3.20`.

---

## 4. Lab 5 Before / After Refactoring Summary

During Phase 8 quality hardening (detailed in `docs/quality_reports/refactoring_summary.md`), the codebase underwent targeted architectural refactorings to exceed all Lab 5 static-analysis thresholds:

| Quality Gate | Pre-Refactor Baseline Issues | Post-Refactor Verified Result |
| :--- | :--- | :--- |
| **Flake8** | `E501` line-length violations (`> 79` chars) in catalog data, SQL DDL, and diagnostic strings | **0 issues** (`exit_code = 0`) |
| **Pylint** | `R0913`/`R0917` too-many-arguments on `Product`, `Order`, and DB insert methods | **9.98 / 10.00** (threshold `>= 9.50`) |
| **Mypy** | Missing annotations on helper lambdas and `multiprocessing` IPC wrappers | **0 errors** across **41 files** |
| **Bandit** | Potential `B311` (`random`), `B105`/`B106` (credential literals), `B603` subprocess alerts | **0 issues** (`0` High/Med/Low, **5,608 LOC**) |
| **Unittest** | Incremental module tests prior to full FastAPI/SQLite integration | **50 passed, 0 failed, 0 skipped** (`7.718s`) |

**Key Refactoring Patterns Applied:**
1. **Parameter Object Pattern:** Replaced wide parameter lists with frozen `@dataclass(frozen=True)` specs (`ProductSpec`, `FlashDealSpec`, `OrderSpec`, `UserCreateSpec`, `ProductRecordSpec`, `OrderPersistSpec`), eliminating every `R0913`/`R0917` warning.
2. **Dependency Inversion:** Introduced `OrderStoreProtocol(Protocol)` in `backend/concurrency/order_worker.py` and self-contained `PBKDF2-HMAC` verification in `AbstractUser` so domain and concurrency packages remain independent of SQLite.
3. **CSPRNG & Secret Hygiene:** Used `secrets.randbelow`, `secrets.token_hex`, and environment/ephemeral `TokenService` keys with 100% parameterized `?` SQL queries.
4. **`spawn`-Safe Multiprocessing Types:** Enforced `multiprocessing.get_context("spawn")` with `TYPE_CHECKING`-guarded IPC annotations (`MpQueue`, `Synchronized`, `MpLock`).

---

## 5. Live Application Verification & UI Screenshots (Lab 10)

All screenshots below were captured from the running FastAPI + SQLite + Vanilla JS application served at `http://127.0.0.1:8000` in Brave Browser with zero external network dependencies.

### 5.1 Desktop Buyer Storefront (`1440x900`)
5-column responsive catalog grid, orange Temu Direct brand header, live Lightning Deals strip with ticking countdown (`Ends in 23:57:14`), category pills, and locally bundled SVG product cards.

![Desktop Storefront](screenshots/desktop_storefront.png)

### 5.2 Spin-the-Wheel Promotional Coupon Vault
Interactive HTML5 Canvas wheel powered by server-side `secrets.randbelow` prize selection (`TEMU10`, `FLASH20`, `MEGA30`, `FACTORY15`, `WELCOME25`, `FREESHIP`) with instant 1-click **Apply Won Coupon to Cart**.

![Spin the Wheel Coupon Vault](screenshots/desktop_wheel.png)

### 5.3 Slide-Out Shopping Cart with Lab 8 Two-Stack Undo/Redo
Cart drawer keyed by `(sku, variant)` displaying live `Undo: 2 | Redo: 0` stack depth counters alongside Lab 4's pure functional pricing breakdown (`Subtotal`, `Flash Deal Savings`, `Coupon (TEMU10)`, `Shipping FREE`, `Estimated Total`).

![Cart Drawer Undo Redo](screenshots/desktop_cart_undo_redo.png)

### 5.4 Orders & Live Lab 7 Background Fulfillment
Order confirmation and live status tracking (`QUEUED -> PROCESSING -> PACKED -> SHIPPED -> DELIVERED`) driven asynchronously by the `"Order-Dispatcher"` and `"Audit-Logger"` daemon threads.

![Orders Live Fulfillment](screenshots/desktop_orders.png)

### 5.5 Manufacturer & Operations Admin Portal (RBAC)
Role-guarded `ManufacturerAdminUser` portal supporting live SKU creation/editing/deletion and manual order status advancement.

![Manufacturer Admin Portal](screenshots/desktop_admin.png)

### 5.6 SCD System Monitor — Lab 6 Batch Fault-Recovery Demo
Interactive 20-order batch settlement injecting a simulated failure at index `7`, loading the atomic JSON checkpoint (`data/checkpoints/batch_settlement_ckpt.json`), and resuming cleanly to **20/20 settled, 0 duplicates, 0 lost records ($390.00)**.

![SCD Monitor Lab 6 Fault Recovery](screenshots/desktop_monitor_lab6.png)

### 5.7 SCD System Monitor — Lab 7 Concurrency & 200,000 IPC Counter
Live `spawn`-mode multiprocessing benchmark comparing 2 threads vs. 2 spawned processes (`48` parallel-scored products) and verifying the shared `Value('i', 0)` + `Lock` IPC counter reaching exact **`200000 / 200000`**.

![SCD Monitor Lab 7 Concurrency](screenshots/desktop_monitor_lab7.png)

### 5.8 Mobile Responsive Storefront (`390x844`)
Mobile-optimized header, stacked hero CTA, and 2-column compact product grid verified at `390x844` viewport.

![Mobile Storefront](screenshots/mobile_storefront.png)

### 5.9 Signature Twist — Group-Buy Factory Drops (Squad Deals Room)
Interactive Squad Deals Room modal (`#squad-dialog`) displaying `SQD-MAGSAFE-03` (`Magnetic MagSafe Car Mount`) reaching **`10 / 10` slots filled** via per-drop `RLock` and Lab 7 daemon thread simulation, turning the native `<progress>` bar Factory Green and unlocking **`-40% Factory Wholesale ($4.79 vs $7.99; Extra Squad Savings -$3.20)`** ready to claim directly into the Shopping Cart.

![Group-Buy Factory Drops Squad Deals Room](screenshots/desktop_squad_drops.png)

---

## 6. Conclusion

By combining strict upfront engineering constraints, a 9-phase prompt-per-branch workflow, an original Group-Buy Factory Drops crowd-pricing twist, Test-Driven Development, automated static analysis, and a 100% offline-resilient runtime, **Temu Direct (`temu-clone`)** satisfies both the e-commerce replication goal and all 11 CSE-301 Software Construction & Development laboratory competencies.
