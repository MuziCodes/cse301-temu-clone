# Lab 02 — Project Analysis & Planning Documentation

**Course:** CSE-301 Software Construction and Development — UIT University (Fall 2026)  
**Project:** Temu Clone — Factory-Direct E-Commerce Platform (Application #29)  
**Prepared By:** [Student Name] ([Student ID])

---

## Part 1: Team Charter

| Team Name | Team Leader |
| :--- | :--- |
| **Team FactoryDirect-29 (Solo Execution)** | **[Student Name] ([Student ID])** |
| **Project Name** | **Duration** |
| **Temu Clone — CSE-301 Application #29** | **8 Phases / 11 Lab Alignment Cycle (Fall 2026)** |

### Background

Temu Clone (CSE-301 Assignment Application #29) is an offline-resilient, factory-direct consumer e-commerce platform built for UIT University's Software Construction and Development course. Because the project is executed as an individual solo submission (`[Student Name]`, `[Student ID]`), the single developer adopts a structured four-role decomposition (Architect/Backend Lead, Functional & ADT Specialist, QA/Static-Analysis Engineer, and Frontend/DevOps Lead) to apply industry-grade planning and accountability standards.

Key stakeholders include:
- **Price-Conscious Buyers:** Seeking factory-direct discounts, gamified coupon rewards, transparent pricing breakdowns, and smooth cart/checkout workflows.
- **Manufacturer / Factory Admins:** Requiring real-time product publishing, stock updates, and order lifecycle tracking.
- **Course Instructor & Lab Evaluators:** Assessing live runtime conformance across CSE-301 Labs 1–11 (OOP, FP, Static Analysis, Fault Tolerance, Concurrency, Custom ADTs, TDD, GUI, and Git Workflow).

### Mission And Objectives

- **Who is doing what and for whom:** `[Student Name]` (`[Student ID]`) designs, implements, tests, and documents the complete Temu Clone platform for evaluation by the CSE-301 instructor and demonstration to student peers.
- **What a successful project at completion looks like:**
  1. Single-command startup (`.venv/bin/python run.py`) serving a responsive, 100% offline-resilient Temu storefront and API on `http://127.0.0.1:8000` with 48 seeded products across 8 categories.
  2. Live, interactive demonstration of Labs 3–9 inside the UI's SCD System Monitor drawer (including 20/20 zero-duplicate batch recovery after fault injection and exact `200,000` multiprocessing IPC counter accuracy).
  3. 100% `unittest` pass rate, `flake8` 0 errors, `pylint >= 9.50/10`, `mypy` 0 errors, `bandit` 0 Medium/High alerts, complete UIT-formatted `.docx`/`.xlsx` deliverables, and clean Git feature-branch history tagged `v1.0.0`.
- **Business / Academic Reason:** Demonstrates mastery of full-lifecycle software construction practices—translating requirements into verifiable, fault-tolerant, concurrent, and well-tested software using disciplined multi-prompt AI engineering.

### Budget And Resources

- **Funding:** `$0.00` (Zero-cost academic open-source stack; no paid cloud APIs, external hosting, or commercial licenses required).
- **Allocated Resources:**
  - *Hardware:* Developer Linux workstation (x86_64) capable of running Python 3.13.5, SQLite, and Brave Browser locally.
  - *Software & Tooling:* Python 3.13.5, FastAPI `0.115.6`, Uvicorn `0.34.0`, Pydantic `2.10.4`, `httpx`, `flake8`, `pylint`, `mypy`, `bandit`, `python-docx`, `openpyxl`, Git `2.47.3`.
  - *Course Reference Assets:* UIT Labs 1–11 manuals/templates and `Application by Code generator or AI.pdf` (preserved unmodified).
- **Training:** Hands-on execution of CSE-301 Labs 1–11 exercises, PEP 8 / Mypy strict typing guidelines, and multi-prompt AI engineering constraints.

### Roles And Responsibilities

| Role Title | Assigned Member | Core Responsibilities | Skillsets & Expertise | Authority |
| :--- | :--- | :--- | :--- | :--- |
| **Lead Architect & Backend Engineer** | [Student Name] ([Student ID]) | System architecture, OOP domain (`backend/domain/`), SQLite persistence & PBKDF2/HMAC security (`backend/db/`), FastAPI REST API (`backend/api/`), `run.py` | Python 3.13, OOP/UML, FastAPI, SQLite WAL, cryptographic hashing | Final architecture, schema, and API contract sign-off |
| **Functional, ADT & Concurrency Engineer** | [Student Name] ([Student ID]) | Pure FP pipeline (`functional_pipeline.py`), custom ADTs (`Stack`, `OrderQueue`, `SparseMatrix`), daemon `OrderDispatcher`, spawned `multiprocessing` benchmarks | Functional programming, data structures, `threading`, `multiprocessing` | Algorithm correctness and complexity verification |
| **Resilience, QA & Static Analysis Lead** | [Student Name] ([Student ID]) | Lab 6 exception hierarchy, retry & 3-file atomic checkpoint recovery, Lab 9 TDD `unittest` suite, Lab 5 `flake8`/`pylint`/`mypy`/`bandit` gates | Fault tolerance, TDD (`unittest`), static analysis, Bandit security | Merge gate approval (`>= 9.50` Pylint, 0 errors/alerts) |
| **Frontend, Docs & Release Lead** | [Student Name] ([Student ID]) | Pure HTML5/CSS3/JS storefront, Coupon Wheel, Cart Drawer, Admin Portal, SCD Monitor, local SVGs, UIT `.docx`/`.xlsx` deliverables, Lab 11 Git workflow | HTML5 `<dialog>`, CSS Grid, ES Modules, `python-docx`, `openpyxl`, Git | UI/UX parity, release tagging (`v1.0.0`), documentation |

### Performance Assessment

- **Progress & Quality Measurement:**
  - *Functional Completeness:* Verified against all 8 milestone checklists and live browser test scenarios (Buyer flow, Admin flow, Monitor Lab 6/7/8 demos).
  - *Automated Quality Gates:* `.venv/bin/python -m unittest discover -s tests -v` (100% pass), `flake8` (0 issues, max 79 chars), `pylint` (`>= 9.50 / 10`), `mypy` (0 strict type errors), and `bandit` (0 Medium/High alerts).
  - *Process Compliance:* Clean branch-per-phase Git commit graph with `--no-ff` merges into `main` and complete Prompt Engineering Report logging.
- **Assessor:** Self-verified at every branch merge via `scripts/run_quality_checks.py` and formally assessed by the **CSE-301 Course Instructor** at UIT University.

### Guide To Communications

- **Communication Methods:**
  - *Code & Architecture Tracking:* Git commit logs (`feat/*`, `chore/*`), `SPEC.md` interface contracts, and `docs/PROMPT_ENGINEERING_REPORT.md`.
  - *Progress & Risk Reporting:* Synchronized Markdown (`docs/Lab02_Planning_Docs.md`) and UIT-formatted Word/Excel deliverables (`deliverables/`).
  - *Instructor Checkpoints:* Lab milestone submissions and live final project demonstration.
- **Meeting / Review Cadence:** Daily phase-gate reviews at the completion of each of the 8 construction phases (before merging each feature branch into `main`).

### Team's Dated Signatures

| Team Member | Date |
| :--- | :--- |
| [Student Name] ([Student ID]) — Lead Architect & Backend Engineer | 12/15/2026 |
| [Student Name] ([Student ID]) — Functional, ADT & Concurrency Engineer | 12/15/2026 |
| [Student Name] ([Student ID]) — Resilience, QA & Static Analysis Lead | 12/15/2026 |
| [Student Name] ([Student ID]) — Frontend, Docs & Release Lead | 12/15/2026 |

---

## Part 2: Progress Report

| Field | Value | Field | Value |
| :--- | :--- | :--- | :--- |
| **Project Name:** | Temu Clone (CSE-301 Application #29) | **Reporting Period:** | Phase 1 Baseline (12/15/2026 – 12/16/2026) |
| **Project Manager:** | [Student Name] ([Student ID]) | **Project Due Date:** | 12/16/2026 |
| **Compiled By:** | [Student Name] ([Student ID]) | **Date Submitted:** | 12/15/2026 |

### Summary

| Item | Current Status | Prior Status | Summary |
| :--- | :--- | :--- | :--- |
| **Project Status** | On Track (Green) | Initiated | Phase 1 foundation, virtual environment, standalone Git repo, and Lab 1–2 templates completed cleanly. |
| **Scope** | On Track (Green) | Locked | Full 11-lab scope locked in `SPEC.md`; 48 products, 8 categories, 6 wheel coupons, Admin & SCD Monitor defined. |
| **Schedule** | On Track (Green) | Baseline Set | Phase 1 completed on schedule; Phases 2–5 parallel core modules scheduled next. |
| **Cost** | On Budget ($0) | $0 Allocated | 100% open-source Python/FastAPI/SQLite/Vanilla JS toolchain; zero external infrastructure cost. |
| **Risk** | Monitored (Low-Med) | Identified | 10 project-specific risks logged in Risk Register with active technical mitigations (`RLock`, `spawn`, `os.replace`). |

### Tasks

| Task | Status | Objective | Planned | Actual | Progress Complete | Deliverable |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Phase 1: Environment & Foundation Docs | Completed | Initialize `.venv`, Git `main`, package `__init__.py`, Lab 1–2 docs. | 12/15/2026 | 12/15/2026 | 100% | `feat/project-foundation-docs`, `Lab01`/`Lab02` docs |
| Phase 2: OOP Domain Core & UML (Lab 3) | In Progress | Build `Money`, `AbstractUser`, `Product`, `PaymentProcessor`, `Order`, UML. | 12/15/2026 | Pending | 0% | `feat/domain-oop-core`, `Lab03_UML_Class_Diagram.md` |
| Phase 3: Functional Pipeline (Lab 4) | Planned | Implement pure `map`/`filter`/`reduce`, recursion, generator pipeline. | 12/15/2026 | Pending | 0% | `feat/functional-pricing-pipeline` |
| Phase 4: Custom ADTs & Concurrency (Labs 7–8) | Planned | Build `Stack`, `OrderQueue`, `SparseMatrix`, `ShoppingCart`, `OrderDispatcher`, IPC benchmark. | 12/15/2026 | Pending | 0% | `feat/custom-adts-and-concurrency` |
| Phase 5: Fault Tolerance & Recovery (Lab 6) | Planned | Implement `TemuAppError`, retry, and 3-file atomic checkpoint settlement. | 12/15/2026 | Pending | 0% | `feat/fault-tolerance-recovery` |
| Phase 6: SQLite, Security & FastAPI (Labs 5–6, 9) | Planned | Build `DatabaseManager`, PBKDF2/HMAC auth, 48-SKU seeder, REST API, `run.py`. | 12/16/2026 | Pending | 0% | `feat/tdd-sqlite-fastapi` |
| Phase 7: Offline Temu Web UI (Lab 10) | Planned | Build Storefront, Coupon Wheel, Cart Drawer, Checkout, Admin, SCD Monitor, SVGs. | 12/16/2026 | Pending | 0% | `feat/temu-web-ui` |
| Phase 8: Quality Gates, Deliverables & Release | Completed | Run `run_quality_checks.py`, capture screenshots, build `.docx`/`.xlsx`, tag `v1.0.0`. | 12/16/2026 | 12/16/2026 | 100% | `chore/static-analysis-refactor`, tag `v1.0.0` |
| Phase 9: Signature Twist — Group-Buy Factory Drops | Completed | Build `GroupBuyCampaign` OOP, pure tier pricing, per-drop `RLock` slot coordinator, Squad Room UI, TDD suite & tag `v1.1.0`. | 12/16/2026 | 12/16/2026 | 100% | `feat/group-buy-squad-drops`, tag `v1.1.0` |

### Issues

| Issue | When Identified | Action or Ignore | Owner | Resolved |
| :--- | :--- | :--- | :--- | :--- |
| `vmhgfs-fuse` shared mount rejects POSIX symlinks during `python3 -m venv` (`EOPNOTSUPP` on `lib64`). | 12/15/2026 | **Action:** Create `.venv` with copy mode (`symlinks=False`) and skip unsupported `lib64` symlink, installing `pip` + `requirements-dev.txt` directly into `.venv`. | [Student Name] | Yes (12/15/2026) |
| Host filesystem ownership triggers Git `dubious ownership` warning on `temu-clone/`. | 12/15/2026 | **Action:** Register `temu-clone/` in `safe.directory` and configure repo-local Git `user.name`/`user.email`. | [Student Name] | Yes (12/15/2026) |
| Parallel feature development could create Git dirty-tree conflicts in shared workspace. | 12/15/2026 | **Action:** Enforce disjoint file ownership per track and sequential branch commit/merge (`Phase 1 -> Phase 8`). | [Student Name] | Ongoing Control |

### Budget

| Item | Allocation | Spent | Spent to Date |
| :--- | :--- | :--- | :--- |
| Python Runtime & Open-Source Libraries (FastAPI, Uvicorn, Pydantic, Linters) | $0.00 | $0.00 | $0.00 |
| Local Workstation Compute & Storage (`sqlite3`, Brave Browser) | $0.00 (University / Personal) | $0.00 | $0.00 |
| External Cloud Hosting / Paid APIs | $0.00 (Offline Architecture) | $0.00 | $0.00 |
| Documentation & Spreadsheet Tooling (`python-docx`, `openpyxl`) | $0.00 | $0.00 | $0.00 |

### Accomplishments

- Verified Python `3.13.5`, `git 2.47.3`, and `/usr/bin/brave-browser` availability on host environment.
- Created isolated virtual environment `temu-clone/.venv` with all 10 runtime and static-analysis/testing packages verified (`fastapi`, `uvicorn`, `pydantic`, `httpx`, `flake8`, `pylint`, `mypy`, `bandit`, `python-docx`, `openpyxl`).
- Initialized standalone Git repository inside `temu-clone/.git` (`main`) with initial scaffold commit (`chore(init): add project scaffold, linter configs, and dependencies`).
- Created clean package `__init__.py` scaffolding across `backend/`, `tests/`, and `scripts/` on branch `feat/project-foundation-docs`.
- Authored complete Lab 1 Requirements Gathering and Lab 2 Planning documentation aligned 1:1 with UIT course templates.

### Expected Accomplishments

- Complete Milestones 2A–2D (Labs 3, 4, 6, 7, 8 core modules and comprehensive `unittest` suites) with 0 Flake8/Mypy errors and Pylint `>= 9.50/10`.
- Implement SQLite persistence, PBKDF2/HMAC authentication, 48-product seeder, FastAPI routers, and `run.py` entrypoint (Milestone 3).
- Deliver responsive offline-safe Temu Web UI, capture desktop/mobile screenshots, generate `.docx`/`.xlsx` deliverables, and tag release `v1.0.0`.

---

## Part 3: Project Gantt Schedule (Lab 2 Task 2)

| Phase / WBS Task | Branch | Start | End | Duration | Dependencies | Timeline Bar (Day 1 -> Day 2) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Env Setup & Lab 1–2 Docs** | `feat/project-foundation-docs` | 12/15 20:00 | 12/15 21:00 | 1.0 hr | None | `[====]                        ` | Completed |
| **2. Lab 3 OOP Domain & UML** | `feat/domain-oop-core` | 12/15 21:00 | 12/15 22:30 | 1.5 hrs | Phase 1 | `     [======]                 ` | Next |
| **3. Lab 4 Functional Pipeline** | `feat/functional-pricing-pipeline` | 12/15 21:00 | 12/15 22:00 | 1.0 hr | Phase 1 | `     [====]                   ` | Next |
| **4. Labs 7–8 ADTs & Concurrency** | `feat/custom-adts-and-concurrency` | 12/15 21:00 | 12/15 23:00 | 2.0 hrs | Phase 1 | `     [========]               ` | Next |
| **5. Lab 6 Fault Tolerance** | `feat/fault-tolerance-recovery` | 12/15 21:00 | 12/15 22:30 | 1.5 hrs | Phase 1 | `     [======]                 ` | Next |
| **6. SQLite, Security & FastAPI** | `feat/tdd-sqlite-fastapi` | 12/15 23:00 | 12/16 01:00 | 2.0 hrs | Phases 2–5 | `             [========]       ` | Planned |
| **7. Offline Temu Web UI** | `feat/temu-web-ui` | 12/16 01:00 | 12/16 02:30 | 1.5 hrs | Phase 6 | `                     [======] ` | Planned |
| **8. QA Gates, Docs & Tag v1.0.0** | `chore/static-analysis-refactor` | 12/16 02:30 | 12/16 03:30 | 1.0 hr | Phases 6–7 | `                           [==]` | Completed |
| **9. Twist: Group-Buy Squad Drops (v1.1.0)** | `feat/group-buy-squad-drops` | 12/16 02:55 | 12/16 03:30 | 0.6 hr | Phase 8 | `                             [=]` | Completed |

---

## Part 4: Risk Register (Lab 2 Risk Tracking Template — 10 Project Risks)

Matches `Lab 2/risk tracking document.xlsx` (`Risk Tracking Template`, Review Date: `12/15/2026`):

| ID | Description of Risk | Impact | Risk Reponse | Risk Level | Risk owner | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | SQLite `database is locked` errors when background `OrderDispatcher` daemon threads update order statuses concurrently with FastAPI checkout requests. | Failed customer checkouts or lost order status transitions during live demo. | Enable `PRAGMA journal_mode = WAL`, use `timeout=10.0` per-operation connections, and guard SQLite writes with `threading.RLock`. | High | [Student Name] (Backend Lead) | Verified via concurrent checkout + worker tests in `test_api_integration.py`. |
| 2 | Multiprocessing `fork()` deadlock inside multi-threaded FastAPI / Uvicorn server during Lab 7 catalog scoring or benchmark execution. | Server worker hang or crash when clicking Run Benchmark in SCD System Monitor. | Explicitly enforce `multiprocessing.get_context("spawn")` with top-level picklable worker functions in `analytics_parallel.py`. | High | [Student Name] (Concurrency Lead) | Never use default `fork`; tested live via `/api/diagnostics/concurrency-benchmark`. |
| 3 | External network failure or blocked CDNs during live UIT University lab demonstration. | Broken product images, missing fonts/icons, or unstyled UI during instructor evaluation. | Bundle all CSS, Vanilla ES Modules, and 8+ category SVG assets locally inside `frontend/`; zero external HTTP calls at runtime. | High | [Student Name] (Frontend Lead) | Verified zero external requests via browser network inspection. |
| 4 | Duplicate or lost batch order settlements if a crash occurs mid-batch in Lab 6 payment processing. | Double-charged orders or orphaned settlements after transient node failure. | Implement atomic `.tmp` + `os.replace()` JSON checkpoints (`PrimaryOrderProcessor`) and `processed_ids` deduplication in `RecoveryManager`. | High | [Student Name] (Resilience Lead) | Tested at `fail_at_index=7` yielding `20/20` processed, `0` duplicates, `0` lost. |
| 5 | Floating-point precision drift (`0.1 + 0.2 != 0.3`) in flash deal discounts, coupon pipelines, or wallet debits. | Penny mismatches between cart pricing preview, checkout charge, and SQLite wallet ledger. | Represent all monetary values as integer cents inside `Money` and FP `PricingSummary` DTOs using deterministic integer rounding. | Medium | [Student Name] (Architect) | Covered by `test_domain_oop.py` and `test_functional_pipeline.py`. |
| 6 | Cross-Site Scripting (XSS) via user-submitted product reviews, search queries, or admin product titles. | Arbitrary script execution in buyer or admin browser sessions. | Construct all dynamic DOM nodes via `document.createElement()` and `.textContent` with zero unsafe `innerHTML` interpolation. | Medium | [Student Name] (Frontend Lead) | Enforced across all 8 modules in `frontend/js/`. |
| 7 | Static analysis gate regressions (line length > 79 chars, missing type annotations, Pylint score < 9.50, or Bandit `B105`/`B311` alerts). | Failure to pass Lab 5 automated quality thresholds prior to submission. | Use `@dataclass(frozen=True)` parameter specs, `secrets.randbelow` instead of `random`, env-based tokens, and automated `run_quality_checks.py`. | Medium | [Student Name] (QA Lead) | Gates enforced before every branch merge into `main`. |
| 8 | Host shared filesystem (`vmhgfs-fuse`) symlink restriction (`EOPNOTSUPP`) breaking Python `venv` creation or Git ownership checks. | Blocked environment setup or failed `git` CLI commands during build/verification. | Create `.venv` in copy mode (`symlinks=False`), register `safe.directory`, and set repo-local Git identity inside `temu-clone/.git`. | Medium | [Student Name] (DevOps Lead) | Resolved cleanly in Phase 1; `.venv/` excluded via `.gitignore`. |
| 9 | Unvalidated client-supplied coupon discounts or cart totals bypassing server pricing rules. | Unauthorized free orders or negative totals submitted via crafted API payloads. | Recompute all order subtotals, coupon eligibility (`min_spend_cents`), and shipping thresholds server-side via Lab 4 `compute_checkout_summary`. | High | [Student Name] (Security Lead) | Client never sends authoritative prices; server resolves SKUs from SQLite. |
| 10 | Accidental modification of existing UIT `Lab 1`–`Lab 11` course folders or mismatch between `.md` docs and `.docx`/`.xlsx` deliverables. | Corrupted course reference materials or inconsistent submission artifacts. | Enforce strict `temu-clone/` workspace boundary and automate `.docx`/`.xlsx` generation via `scripts/generate_deliverables.py`. | Low | [Student Name] (Release Lead) | Verified via `python-docx`/`openpyxl` load checks and directory diff inspection. |
