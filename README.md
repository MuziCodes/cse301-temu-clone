# Temu Direct — Offline-Resilient Temu Clone (CSE-301 Application #29)

A full-stack, 100% offline-resilient clone of **Temu** (*"A rapidly growing e-commerce app offering deeply discounted consumer goods directly from manufacturers"*)—enhanced with an original signature twist, **Group-Buy Factory Drops ("Squad Deals")**—built for **CSE-301 Software Construction & Development (Fall 2026)** at UIT University.

Designed for zero-failure live classroom evaluation: **zero Node.js build steps**, **zero external CDN dependencies**, auto-seeded SQLite persistence, and a built-in **SCD System Monitor** demonstrating Labs 3–9 live inside the web interface.

---

## Key Capabilities & CSE-301 Lab Alignment

| Lab | Concept | Implementation in `temu-clone/` |
| :--- | :--- | :--- |
| **Lab 1** | Requirements Gathering | `docs/Lab01_Requirements_Gathering.md`, `deliverables/Lab01_Requirements_Gathering.docx` |
| **Lab 2** | Planning, Charter & Risks | `docs/Lab02_Planning_Docs.md`, `deliverables/Lab02_Team_Charter.docx`, `Lab02_Progress_Report.docx`, `Lab02_Risk_Tracking.xlsx` |
| **Lab 3** | OOP & UML Design | `backend/domain/` (`Money`, `AbstractUser`, `Product`, `FlashDealProduct`, `CategoryNode`, `PaymentProcessor` polymorphism, `Order` composition), `docs/Lab03_UML_Class_Diagram.md` |
| **Lab 4** | Functional Programming | `backend/domain/functional_pipeline.py` (frozen DTOs, `compose()`, `map`/`filter`/`reduce` pricing & catalog pipelines, recursive `flatten_category_tree()`, lazy generator `stream_lightning_deals()`) |
| **Lab 5** | Static Analysis & Refactoring | `.flake8`, `.pylintrc`, `pyproject.toml`, `scripts/run_quality_checks.py`, `docs/quality_reports/` (`flake8` 0, `pylint` 9.98/10, `mypy` 0, `bandit` 0) |
| **Lab 6** | Fault Tolerance & Recovery | `backend/resilience/` (`TemuAppError` hierarchy, `execute_with_retry()`, 3-file atomic JSON checkpoint batch settlement) |
| **Lab 7** | Concurrency & IPC | `backend/concurrency/` (`OrderDispatcher` daemon threads + `spawn` multiprocessing catalog scoring & `200,000` shared IPC counter benchmark) |
| **Lab 8** | Custom ADTs | `backend/adt/` (Two-Stack `CartUndoRedoManager`, thread-safe FIFO `OrderQueue`, COO/CSR `SparseMatrix` cosine-similarity recommendations) |
| **Lab 9** | TDD & `unittest` Suite | `tests/` — 57 automated unit, concurrency stress, and FastAPI integration tests (`100%` passing) |
| **Lab 10** | AI-Driven GUI | `frontend/` (Pure HTML5 / CSS3 / Vanilla ES Modules, native `<dialog>` modals, native `<progress>` tier bars, local SVG artwork) + `docs/screenshots/*.png` |
| **Lab 11** | Git & GitHub Workflow | 9 semantic feature branches merged via `--no-ff` into `main` + annotated tags `v1.0.0` & `v1.1.0` |
| **Twist** | Group-Buy Factory Drops ("Squad Deals") | `backend/domain/group_buy.py`, `backend/db/group_buy_repo.py`, `backend/concurrency/squad_simulator.py`, `backend/api/group_buy.py`, `frontend/js/squad_drops.js` (live tiered crowd-pricing: `3 -> -15%`, `5 -> -25%`, `10 -> -40% Wholesale`, per-drop `RLock`, Lab 7 wave simulator, direct Cart wholesale lock) |

---

## Quick Start (Single-Command Launch)

### Prerequisites
- Python **3.13+** (verified on Python `3.13.5`)
- Isolated virtual environment already configured at `temu-clone/.venv` (or recreate via instructions below)

### 1. Recreate Virtual Environment (If Cloning Fresh)

```bash
cd temu-clone
python3 -m venv .venv || python3 -m venv --copies .venv
.venv/bin/pip install -r requirements-dev.txt
```

*(Note: On shared `vmhgfs-fuse` mounts that restrict POSIX symlinks, `--copies` ensures clean virtual environment creation without symlink errors.)*

### 2. Run the Application

```bash
.venv/bin/python run.py
```

Open **`http://127.0.0.1:8000`** in your browser.
- On first startup, `run.py` automatically creates `data/` and `data/checkpoints/`, initializes SQLite (`data/temu_clone.db` in WAL mode), idempotently seeds **8 nested categories**, **48 factory-direct products**, **6 Spin-the-Wheel coupons**, synthetic user-item ratings, and demo accounts, and starts the Lab 7 background fulfillment daemon threads.

---

## Demo Credentials

One-click **Demo Buyer ($500)** and **Demo Admin** buttons are built into the top utility bar, or you can sign in manually:

| Role | Email | Password | Capabilities |
| :--- | :--- | :--- | :--- |
| **Buyer (`BuyerUser`)** | `buyer@temu-demo.local` | `Buyer123!` | `$500.00` Temu Wallet, Spin-the-Wheel Coupon Vault, Cart Undo/Redo, Wishlist, Reviews, Checkout, Order Tracking |
| **Manufacturer Admin (`ManufacturerAdminUser`)** | `admin@temu-demo.local` | `Admin123!` | Factory Portal CRUD (create/edit/delete SKUs), inventory management, manual order fulfillment advancement |

---

## Instructor Live-Demo Walkthrough Script (Labs 1–11)

Follow this 5-minute sequence during evaluation:

1. **Storefront & Lab 4 Functional Filtering (Lab 10 & Lab 4):**
   - Point out zero external requests (local SVGs under `frontend/assets/products/`), the 5-column responsive grid, and the ticking **Lightning Deals** countdown strip.
   - Use the search bar, category pills, max-price slider, **Flash Deals Only** toggle, and sort selector (evaluated cleanly through `filter_and_rank_catalog()`).
2. **Signature Twist — Group-Buy Factory Drops ("Squad Deals") (Labs 3, 4, 6, 7 & 10):**
   - Click **Demo Buyer ($500)** -> click **Squad Drops** in the sticky header (or scroll to the **Group-Buy Factory Drops** showcase strip).
   - Select a live drop (e.g., `SQD-MAGSAFE-03` at `7/10`), click **Join This Squad** (thread-safe per-drop `RLock` slot lock), then click **Simulate 3 Buyers Joining (Lab 7 Thread)** to watch teammates arrive live, filling the native `<progress>` bar to `10/10` and unlocking **-40% Factory Wholesale**.
   - Click **Claim Squad Price to Cart** to lock the wholesale rate straight into the Cart Drawer showing **Squad Wholesale Savings** alongside Lab 8 Undo/Redo.
3. **Gamified Coupon Vault & CSPRNG (Lab 6 Security / Bandit):**
   - Click **Demo Buyer ($500)** -> click **Spin Wheel** -> click **Spin the Wheel**.
   - Explain that prize selection uses `secrets.randbelow` (zero `import random`) and persists the coupon server-side. Click **Apply Won Coupon to Cart**.
3. **Cart Variants & Lab 8 Two-Stack Undo/Redo:**
   - Open any product card, select a variant, add items to cart, and add a second item or adjust quantity.
   - Open the **Cart Drawer** and click **Undo** and **Redo** while watching the live `Undo: N | Redo: M` Lab 8 stack depth indicator and Lab 4 functional price breakdown (`Subtotal`, `Flash Deal Savings`, `Coupon`, `Shipping`, `Estimated Total`).
4. **Polymorphic Checkout & Lab 7 Threaded Fulfillment (Lab 3 & Lab 7):**
   - Click **Proceed to Checkout**, switch between **Card** (Luhn check), **Temu Wallet** (atomic SQLite debit), and **Cash on Delivery** (`$1.99` COD fee), and place an order.
   - Open **Orders** to watch the `"Order-Dispatcher"` daemon thread automatically advance the order from `QUEUED` -> `PROCESSING` -> `PACKED` -> `SHIPPED`.
5. **Manufacturer / Admin Portal (Lab 3 RBAC):**
   - Click **Demo Admin** -> **Factory Portal**, create a new product (e.g., `SKU-9001`), verify it appears live on the storefront, and manually advance an order to `DELIVERED`.
6. **SCD System Monitor — Labs 5, 6, 7, 8 & 9 Live Diagnostics:**
   - Click **SCD System Monitor** in the top bar:
     - **Lab 6 Fault Recovery:** Leave failure index at `7` and click **Run Batch Fault-Recovery Demo** -> confirms `20/20` orders settled, `0` duplicates, `0` lost via atomic JSON checkpoint recovery.
     - **Lab 7 Concurrency:** Click **Run Thread vs Spawn Benchmark & 200k IPC Counter** -> displays thread vs. `spawn` multiprocessing timings, `48` parallel-scored products, and exact **`200000 / 200000`** shared `Value`+`Lock` IPC counter.
     - **Lab 8 Custom ADTs:** Click **Refresh ADT Snapshots** -> inspects `CartUndoRedoManager` stack depths, FIFO `OrderQueue` items, and `SparseMatrix` COO/CSR non-zero density.
     - **Lab 5 & 9 Quality:** Displays live loaded metrics from `docs/quality_reports/summary.json`.

---

## Automated Quality Gates & Deliverables Regeneration

Run the full Lab 5 & Lab 9 verification harness:

```bash
.venv/bin/python scripts/run_quality_checks.py
```

Or execute individual gates directly:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/flake8 backend tests run.py scripts
.venv/bin/pylint backend run.py scripts
.venv/bin/mypy backend run.py scripts
.venv/bin/bandit -r backend run.py scripts
```

Regenerate all 5 UIT-formatted Word (`.docx`) and Excel (`.xlsx`) submission files in `deliverables/`:

```bash
.venv/bin/python scripts/generate_deliverables.py
```

---

## Project Structure

```text
temu-clone/
├── run.py                          # Single-command FastAPI + worker launcher
├── backend/
│   ├── domain/                     # Lab 3 OOP + Lab 4 Pure Functional Pipeline + Cart
│   ├── adt/                        # Lab 8 Stack/UndoRedo, FIFO OrderQueue, COO/CSR SparseMatrix
│   ├── resilience/                 # Lab 6 Exceptions, Retry, 3-file Checkpoint Recovery
│   ├── concurrency/                # Lab 7 OrderDispatcher threads & spawn multiprocessing
│   ├── db/                         # Parameterized SQLite WAL manager, PBKDF2/HMAC, 48-SKU seeder
│   └── api/                        # FastAPI routers, schemas, global TemuAppError handler
├── frontend/                       # Lab 10 Pure HTML5 / CSS3 / Vanilla ES Modules + local SVGs
├── tests/                          # Lab 9 TDD unittest suites (50 tests)
├── scripts/
│   ├── run_quality_checks.py       # Automated Lab 5 & Lab 9 gate runner
│   └── generate_deliverables.py    # Automated .docx / .xlsx portfolio builder
├── docs/
│   ├── Lab01_Requirements_Gathering.md
│   ├── Lab02_Planning_Docs.md
│   ├── Lab03_UML_Class_Diagram.md
│   ├── PROMPT_ENGINEERING_REPORT.md
│   ├── quality_reports/            # Saved flake8, pylint, mypy, bandit, unittest & refactoring logs
│   └── screenshots/                # Desktop & mobile UI verification PNGs
└── deliverables/                   # UIT-formatted .docx and .xlsx submission files
```

---

## Lab 11 GitHub Push Instructions

This repository is structured with 9 semantic feature branches merged via `--no-ff` into `main` and tagged `v1.0.0` / `v1.1.0`. To publish to a new GitHub repository:

```bash
cd temu-clone
git remote add origin https://github.com/<your-username>/cse301-temu-clone.git
git push -u origin main --tags
```

To inspect the local branch and release tag history prior to pushing:

```bash
git log --graph --oneline --decorate --all
git tag -l -n3
```
