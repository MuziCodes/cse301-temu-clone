"""Primary batch order processor with atomic checkpointing (Lab 6)."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping, Sequence

from backend.resilience.exceptions import (
    CheckpointError,
    SimulatedBatchFailureError,
)


@dataclass(frozen=True)
class BatchOrderRecord:
    """Immutable order record settled during a batch run."""

    order_id: str
    amount_cents: int

    def __post_init__(self) -> None:
        """Validate record fields."""
        if not self.order_id.strip():
            raise ValueError("order_id must not be empty")
        if self.amount_cents < 0:
            raise ValueError("amount_cents must be non-negative")


@dataclass
class CheckpointState:
    """Mutable progress snapshot serialized to atomic checkpoints."""

    total_orders: int
    last_index: int
    processed_ids: list[str]
    settled_cents: int
    failure_injected_at: int | None
    events: list[dict[str, Any]]
    status: str = "STARTED"

    def to_payload(self) -> dict[str, Any]:
        """Convert checkpoint state into a JSON-serializable dictionary."""
        return {
            "version": 1,
            "status": self.status,
            "total_orders": self.total_orders,
            "last_index": self.last_index,
            "processed_ids": list(self.processed_ids),
            "settled_cents": self.settled_cents,
            "failure_injected_at": self.failure_injected_at,
            "events": list(self.events),
        }


def save_checkpoint_atomic(
    checkpoint_path: Path | str,
    payload: Mapping[str, Any],
) -> Path:
    """Persist checkpoint JSON atomically via temp file and ``os.replace``.

    Writes to a temporary file inside the target directory, flushes and
    syncs it to disk, and atomically replaces ``checkpoint_path``.
    """
    target_path = Path(checkpoint_path)
    tmp_path: Path | None = None

    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(dict(payload), indent=2, sort_keys=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target_path.parent,
            prefix=f".{target_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(serialized)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, target_path)
    except (OSError, TypeError, ValueError) as exc:
        raise CheckpointError(
            f"Failed to write checkpoint '{target_path}': {exc}",
            details={"checkpoint_path": str(target_path)},
        ) from exc
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    return target_path


class PrimaryOrderProcessor:
    """Processes batch orders sequentially while persisting checkpoints."""

    def process_batch(
        self,
        records: Sequence[BatchOrderRecord],
        checkpoint_path: Path | str,
        fail_at_index: int | None = 7,
    ) -> dict[str, Any]:
        """Settle *records* and persist progress after every record.

        Raises :class:`SimulatedBatchFailureError` when ``fail_at_index`` is
        reached, leaving a consistent atomic checkpoint on disk for recovery.
        """
        target_path = Path(checkpoint_path)
        seen_ids: set[str] = set()
        duplicate_count = 0
        state = CheckpointState(
            total_orders=len(records),
            last_index=-1,
            processed_ids=[],
            settled_cents=0,
            failure_injected_at=fail_at_index,
            events=[
                {
                    "phase": "primary",
                    "event": "batch_started",
                    "total_orders": len(records),
                    "fail_at_index": fail_at_index,
                }
            ],
            status="STARTED",
        )
        save_checkpoint_atomic(target_path, state.to_payload())

        for idx, record in enumerate(records):
            if fail_at_index is not None and idx == fail_at_index:
                state.status = "FAILED"
                state.events.append(
                    {
                        "phase": "primary",
                        "event": "simulated_failure",
                        "index": idx,
                        "order_id": record.order_id,
                    }
                )
                save_checkpoint_atomic(target_path, state.to_payload())
                raise SimulatedBatchFailureError(
                    f"Simulated primary failure at index {idx} "
                    f"({record.order_id})",
                    details={
                        "fail_at_index": idx,
                        "last_index": state.last_index,
                        "processed_count": len(state.processed_ids),
                    },
                )

            if record.order_id in seen_ids:
                duplicate_count += 1
                continue

            seen_ids.add(record.order_id)
            state.processed_ids.append(record.order_id)
            state.settled_cents += record.amount_cents
            state.last_index = idx
            state.status = "IN_PROGRESS"
            state.events.append(
                {
                    "phase": "primary",
                    "event": "order_settled",
                    "index": idx,
                    "order_id": record.order_id,
                    "amount_cents": record.amount_cents,
                }
            )
            save_checkpoint_atomic(target_path, state.to_payload())

        state.status = "COMPLETED"
        state.failure_injected_at = None
        state.events.append(
            {
                "phase": "primary",
                "event": "batch_completed",
                "processed_count": len(state.processed_ids),
            }
        )
        save_checkpoint_atomic(target_path, state.to_payload())
        lost_count = sum(
            1 for item in records if item.order_id not in seen_ids
        )
        return {
            "total_orders": len(records),
            "processed_count": len(state.processed_ids),
            "primary_processed": len(state.processed_ids),
            "recovered_count": 0,
            "duplicate_count": duplicate_count,
            "lost_count": lost_count,
            "failure_injected_at": None,
            "total_settled_cents": state.settled_cents,
            "checkpoint_file": str(target_path),
            "events": state.events,
        }
