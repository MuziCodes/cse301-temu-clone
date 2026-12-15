"""SCD System Monitor diagnostics router (Labs 5, 6, 7, 8, and 9)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends

from backend.api.deps import (
    AppContainer,
    build_rating_sparse_matrix,
    get_container,
)
from backend.api.schemas import FaultDemoRequest
from backend.concurrency.analytics_parallel import (
    parallel_score_catalog,
    run_thread_vs_process_benchmark,
)
from backend.resilience.settlement_controller import SettlementController

router = APIRouter(prefix="/api/diagnostics", tags=["diagnostics"])

_QUALITY_SUMMARY_PATH = Path("docs/quality_reports/summary.json")


def _load_quality_summary() -> dict[str, Any]:
    if not _QUALITY_SUMMARY_PATH.exists():
        return {
            "status": "pending",
            "message": (
                "Run scripts/run_quality_checks.py to generate reports."
            ),
        }
    try:
        loaded = json.loads(_QUALITY_SUMMARY_PATH.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            return loaded
    except (OSError, ValueError):
        pass
    return {
        "status": "pending",
        "message": "Quality summary unavailable; rerun quality checks.",
    }


@router.get("/overview")
def get_diagnostics_overview(
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Inspect live Lab 8 ADTs, Lab 7 concurrency, and Lab 5/9 quality."""
    matrix, _, _ = build_rating_sparse_matrix(container.db)
    row_ptr, _, _ = matrix.to_csr()
    coo_rows, _, _ = matrix.to_coo()

    lab8_adts = {
        "order_queue": {
            "size": container.order_queue.size(),
            "is_empty": container.order_queue.is_empty(),
            "snapshot": container.order_queue.snapshot(),
        },
        "cart_undo_redo": container.cart_adt_stats(),
        "sparse_matrix": {
            "rows": matrix.rows,
            "cols": matrix.cols,
            "non_zero_count": matrix.non_zero_count(),
            "density": round(matrix.density(), 6),
            "coo_entries": len(coo_rows),
            "csr_row_ptr_len": len(row_ptr),
        },
    }
    return {
        "lab8_adts": lab8_adts,
        "lab7_concurrency": {
            **container.dispatcher.get_status(),
            "squad_coordinator": container.squad_coordinator.get_status(),
        },
        "lab5_lab9_quality": _load_quality_summary(),
    }


@router.post("/fault-recovery-demo")
def run_fault_recovery_demo(
    payload: FaultDemoRequest | None = None,
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Execute Lab 6 3-file primary/recovery batch settlement trace."""
    fail_idx = 7 if payload is None else payload.fail_at_index
    ckpt_dir = container.db.db_path.parent / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = ckpt_dir / "batch_settlement_ckpt.json"
    controller = SettlementController()
    return controller.run_batch_settlement(
        fail_at_index=fail_idx,
        checkpoint_path=ckpt_path,
    )


@router.post("/concurrency-benchmark")
def run_concurrency_benchmark(
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Run Lab 7 thread-vs-spawn benchmark, 200k IPC counter, and scoring."""
    benchmark = run_thread_vs_process_benchmark()
    snapshots = container.db.list_product_snapshots()
    scored = parallel_score_catalog(snapshots, workers=2)
    return {
        **benchmark,
        "scored_count": len(scored),
        "top_scored_products": scored[:5],
    }
