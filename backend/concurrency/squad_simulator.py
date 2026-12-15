"""Thread-safe Group-Buy slot coordinator & live teammate simulator (Lab 7).

Provides per-drop ``threading.RLock`` synchronization to guarantee zero
oversold slots under concurrent buyer traffic, plus a named daemon thread
simulator for live classroom demonstrations of dynamic tier unlocking.
"""

from __future__ import annotations

import secrets
import threading
import time
from typing import Any

from backend.db.group_buy_repo import GroupBuyRepository
from backend.resilience.exceptions import SquadDropError

_SIMULATED_NAMES: tuple[str, ...] = (
    "Amina R.",
    "Zafar H.",
    "Mehwish K.",
    "Kamran S.",
    "Laiba N.",
    "Farhan A.",
    "Sadia M.",
    "Rehan T.",
    "Hafsa B.",
    "Taimoor Z.",
    "Eman Q.",
    "Waleed F.",
)


class SquadDropCoordinator:
    """Coordinates thread-safe Squad Drop joins and simulated join waves."""

    def __init__(self, repo: GroupBuyRepository) -> None:
        """Initialize lock registry, stop event, and live wave telemetry."""
        self._repo = repo
        self._registry_lock = threading.Lock()
        self._drop_locks: dict[str, threading.RLock] = {}
        self._stop_event = threading.Event()
        self._wave_threads: list[threading.Thread] = []
        self._total_locked_joins: int = 0
        self._total_waves_started: int = 0

    def _lock_for_drop(self, drop_id: str) -> threading.RLock:
        """Return or create a dedicated RLock for one Squad Drop."""
        with self._registry_lock:
            lock = self._drop_locks.get(drop_id)
            if lock is None:
                lock = threading.RLock()
                self._drop_locks[drop_id] = lock
            return lock

    def join_drop(
        self,
        drop_id: str,
        member_id: str,
        display_name: str,
        is_simulated: bool = False,
    ) -> dict[str, Any]:
        """Acquire per-drop lock and execute atomic slot reservation."""
        drop_lock = self._lock_for_drop(drop_id)
        with drop_lock:
            result = self._repo.join_drop_atomic(
                drop_id=drop_id,
                member_id=member_id,
                display_name=display_name,
                is_simulated=is_simulated,
            )
            with self._registry_lock:
                self._total_locked_joins += 1
            return result

    def _run_wave_worker(
        self,
        drop_id: str,
        count: int,
        delay_seconds: float,
    ) -> int:
        """Add up to ``count`` simulated teammates under per-drop lock."""
        added = 0
        for idx in range(count):
            if self._stop_event.is_set():
                break
            if delay_seconds > 0 and idx > 0:
                if self._stop_event.wait(delay_seconds):
                    break
            suffix = secrets.token_hex(3)
            name_idx = secrets.randbelow(len(_SIMULATED_NAMES))
            label = _SIMULATED_NAMES[name_idx]
            member_id = f"sim-{suffix}-{idx}"
            try:
                self.join_drop(
                    drop_id=drop_id,
                    member_id=member_id,
                    display_name=label,
                    is_simulated=True,
                )
                added += 1
            except SquadDropError:
                break
        return added

    def simulate_wave(
        self,
        drop_id: str,
        count: int = 3,
        delay_seconds: float = 0.45,
        sync: bool = False,
    ) -> dict[str, Any]:
        """Trigger a wave of simulated buyers joining ``drop_id``."""
        safe_count = max(1, min(5, count))
        campaign = self._repo.get_campaign(drop_id)
        if campaign.member_count() >= campaign.max_slots:
            raise SquadDropError(
                f"Squad Drop '{drop_id}' is already at full capacity."
            )

        with self._registry_lock:
            self._total_waves_started += 1
            wave_num = self._total_waves_started

        if sync:
            added = self._run_wave_worker(
                drop_id=drop_id,
                count=safe_count,
                delay_seconds=0.0,
            )
            updated = self._repo.get_campaign(drop_id).to_dict()
            return {
                "mode": "sync",
                "thread_name": threading.current_thread().name,
                "requested": safe_count,
                "added": added,
                "drop": updated,
            }

        thread_name = f"Squad-Wave-{wave_num}"
        worker = threading.Thread(
            target=self._run_wave_worker,
            args=(drop_id, safe_count, delay_seconds),
            name=thread_name,
            daemon=True,
        )
        with self._registry_lock:
            self._wave_threads = [
                t for t in self._wave_threads if t.is_alive()
            ]
            self._wave_threads.append(worker)
        worker.start()
        return {
            "mode": "async_thread",
            "thread_name": thread_name,
            "requested": safe_count,
            "started_at": round(time.time(), 3),
            "drop": campaign.to_dict(),
        }

    def stop(self, timeout_seconds: float = 2.0) -> None:
        """Signal simulated wave threads to stop and join cleanly."""
        self._stop_event.set()
        with self._registry_lock:
            threads = list(self._wave_threads)
        for thread in threads:
            if thread.is_alive():
                thread.join(timeout=timeout_seconds)

    def get_status(self) -> dict[str, Any]:
        """Expose live concurrency metrics for SCD System Monitor."""
        with self._registry_lock:
            active_waves = [
                t.name for t in self._wave_threads if t.is_alive()
            ]
            return {
                "active_wave_threads": active_waves,
                "tracked_drop_locks": len(self._drop_locks),
                "total_locked_joins": self._total_locked_joins,
                "total_waves_started": self._total_waves_started,
            }
