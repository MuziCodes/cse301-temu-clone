"""Recovery manager for resuming batch settlement from checkpoints (Lab 6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from backend.resilience.exceptions import CheckpointError
from backend.resilience.primary_processor import (
    BatchOrderRecord,
    CheckpointState,
    save_checkpoint_atomic,
)


def _load_checkpoint(checkpoint_path: Path) -> dict[str, Any]:
    """Read and validate JSON checkpoint payload from disk."""
    try:
        with checkpoint_path.open("r", encoding="utf-8") as ckpt_file:
            raw_payload: Any = json.load(ckpt_file)
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckpointError(
            f"Unable to load checkpoint '{checkpoint_path}': {exc}",
            details={"checkpoint_path": str(checkpoint_path)},
        ) from exc

    if not isinstance(raw_payload, dict):
        raise CheckpointError(
            "Checkpoint payload must be a JSON object",
            details={"checkpoint_path": str(checkpoint_path)},
        )

    last_index = raw_payload.get("last_index")
    processed_ids = raw_payload.get("processed_ids")
    settled_cents = raw_payload.get("settled_cents")

    if not isinstance(last_index, int) or last_index < -1:
        raise CheckpointError("Checkpoint contains invalid last_index")
    if not isinstance(processed_ids, list) or not all(
        isinstance(item, str) for item in processed_ids
    ):
        raise CheckpointError("Checkpoint contains invalid processed_ids")
    if not isinstance(settled_cents, int) or settled_cents < 0:
        raise CheckpointError("Checkpoint contains invalid settled_cents")

    return raw_payload


class RecoveryManager:
    """Restores partial checkpoints and resumes remaining orders safely."""

    def recover_and_resume(
        self,
        records: Sequence[BatchOrderRecord],
        checkpoint_path: Path | str,
    ) -> dict[str, Any]:
        """Resume settlement from ``last_index + 1`` with zero duplicates."""
        target_path = Path(checkpoint_path)
        checkpoint = _load_checkpoint(target_path)
        raw_events = checkpoint.get("events", [])
        state = CheckpointState(
            total_orders=len(records),
            last_index=checkpoint["last_index"],
            processed_ids=list(checkpoint["processed_ids"]),
            settled_cents=checkpoint["settled_cents"],
            failure_injected_at=checkpoint.get("failure_injected_at"),
            events=list(raw_events) if isinstance(raw_events, list) else [],
            status="RECOVERING",
        )

        seen_ids: set[str] = set()
        duplicate_count = 0
        for order_id in state.processed_ids:
            if order_id in seen_ids:
                duplicate_count += 1
            else:
                seen_ids.add(order_id)

        primary_processed = len(seen_ids)
        recovered_count = 0
        resume_start = state.last_index + 1

        state.events.append(
            {
                "phase": "recovery",
                "event": "recovery_started",
                "resume_from_index": resume_start,
                "primary_processed": primary_processed,
            }
        )

        for idx in range(resume_start, len(records)):
            record = records[idx]
            if record.order_id in seen_ids:
                duplicate_count += 1
                state.events.append(
                    {
                        "phase": "recovery",
                        "event": "duplicate_skipped",
                        "index": idx,
                        "order_id": record.order_id,
                    }
                )
                continue

            seen_ids.add(record.order_id)
            state.processed_ids.append(record.order_id)
            state.settled_cents += record.amount_cents
            recovered_count += 1
            state.last_index = idx
            state.events.append(
                {
                    "phase": "recovery",
                    "event": "order_recovered",
                    "index": idx,
                    "order_id": record.order_id,
                    "amount_cents": record.amount_cents,
                }
            )
            save_checkpoint_atomic(target_path, state.to_payload())

        lost_count = sum(
            1 for item in records if item.order_id not in seen_ids
        )
        state.status = "COMPLETED"
        state.events.append(
            {
                "phase": "recovery",
                "event": "recovery_completed",
                "processed_count": len(seen_ids),
                "recovered_count": recovered_count,
                "duplicate_count": duplicate_count,
                "lost_count": lost_count,
            }
        )
        save_checkpoint_atomic(target_path, state.to_payload())

        return {
            "total_orders": len(records),
            "processed_count": len(seen_ids),
            "primary_processed": primary_processed,
            "recovered_count": recovered_count,
            "duplicate_count": duplicate_count,
            "lost_count": lost_count,
            "failure_injected_at": state.failure_injected_at,
            "total_settled_cents": state.settled_cents,
            "checkpoint_file": str(target_path),
            "events": state.events,
        }
