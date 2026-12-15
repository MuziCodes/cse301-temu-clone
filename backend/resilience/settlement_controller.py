"""Batch settlement controller coordinating primary and recovery (Lab 6)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from backend.resilience.exceptions import SimulatedBatchFailureError
from backend.resilience.primary_processor import (
    BatchOrderRecord,
    PrimaryOrderProcessor,
)
from backend.resilience.recovery_manager import RecoveryManager

DEFAULT_CHECKPOINT_PATH = Path("data/checkpoints/batch_settlement_ckpt.json")


class SettlementController:
    """Orchestrates primary batch settlement and checkpoint recovery."""

    def __init__(
        self,
        primary_processor: PrimaryOrderProcessor | None = None,
        recovery_manager: RecoveryManager | None = None,
    ) -> None:
        """Initialize controller with primary and recovery collaborators."""
        self._primary: PrimaryOrderProcessor = (
            primary_processor
            if primary_processor is not None
            else PrimaryOrderProcessor()
        )
        self._recovery: RecoveryManager = (
            recovery_manager
            if recovery_manager is not None
            else RecoveryManager()
        )

    @staticmethod
    def build_default_batch(count: int = 20) -> list[BatchOrderRecord]:
        """Build deterministic sample batch records for settlement demos."""
        return [
            BatchOrderRecord(
                order_id=f"BATCH-{idx + 1:03d}",
                amount_cents=1000 + idx * 100,
            )
            for idx in range(count)
        ]

    def run_batch_settlement(
        self,
        records: Sequence[BatchOrderRecord] | None = None,
        fail_at_index: int | None = 7,
        checkpoint_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """Execute a fresh batch run with automatic failure handoff.

        Removes any stale target checkpoint file before invoking the primary
        processor so repeated controller runs stay isolated and deterministic.
        """
        batch_records = (
            list(records)
            if records is not None
            else self.build_default_batch()
        )
        target_path = (
            Path(checkpoint_path)
            if checkpoint_path is not None
            else DEFAULT_CHECKPOINT_PATH
        )

        if target_path.exists():
            target_path.unlink(missing_ok=True)

        result: dict[str, Any] = {}
        try:
            result = self._primary.process_batch(
                records=batch_records,
                checkpoint_path=target_path,
                fail_at_index=fail_at_index,
            )
        except SimulatedBatchFailureError as exc:
            recovered = self._recovery.recover_and_resume(
                records=batch_records,
                checkpoint_path=target_path,
            )
            events = list(recovered.get("events", []))
            events.append(
                {
                    "phase": "controller",
                    "event": "handoff_completed",
                    "reason": exc.message,
                }
            )
            recovered["events"] = events
            if recovered.get("failure_injected_at") is None:
                recovered["failure_injected_at"] = fail_at_index
            result = recovered
        else:
            events = list(result.get("events", []))
            events.append(
                {
                    "phase": "controller",
                    "event": "completed_without_recovery",
                }
            )
            result["events"] = events

        return result
