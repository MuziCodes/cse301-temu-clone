"""Threaded OrderDispatcher and Audit-Logger engine (Lab 7)."""

import queue
import threading
import time
from typing import Any, Protocol

from backend.adt.queue_adt import OrderQueue


class OrderStoreProtocol(Protocol):
    """Protocol decoupling OrderDispatcher from concrete persistence."""

    def advance_order_status(self, order_id: str) -> str | None:
        """Advance an order's status one step and return the new status."""


class OrderDispatcher:
    """Background daemon dispatcher advancing queued orders with audit logs."""

    _MAX_AUDIT_ENTRIES = 200

    def __init__(
        self,
        store: OrderStoreProtocol,
        order_queue: OrderQueue[str] | None = None,
        step_delay_seconds: float = 1.5,
        auto_terminal_status: str = "SHIPPED",
    ) -> None:
        """Configure dispatcher store, queue, pacing, and target status."""
        if step_delay_seconds < 0.0:
            raise ValueError("step_delay_seconds must be non-negative.")
        if not auto_terminal_status.strip():
            raise ValueError("auto_terminal_status must be non-empty.")

        self._store = store
        self._queue: OrderQueue[str] = (
            order_queue if order_queue is not None else OrderQueue()
        )
        self._step_delay_seconds = float(step_delay_seconds)
        self._auto_terminal_status = auto_terminal_status
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._wakeup_event = threading.Event()
        self._audit_queue: queue.SimpleQueue[dict[str, Any]] = (
            queue.SimpleQueue()
        )
        self._audit_log: list[dict[str, Any]] = []
        self._processed_orders = 0
        self._running = False
        self._dispatcher_thread: threading.Thread | None = None
        self._audit_thread: threading.Thread | None = None

    def start(self) -> None:
        """Start Order-Dispatcher and Audit-Logger daemon threads."""
        with self._lock:
            if self._running:
                return
            self._stop_event.clear()
            self._wakeup_event.clear()
            self._dispatcher_thread = threading.Thread(
                target=self._dispatcher_loop,
                name="Order-Dispatcher",
                daemon=True,
            )
            self._audit_thread = threading.Thread(
                target=self._audit_loop,
                name="Audit-Logger",
                daemon=True,
            )
            self._running = True
            self._dispatcher_thread.start()
            self._audit_thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        """Idempotently signal worker threads to stop and join them."""
        with self._lock:
            self._stop_event.set()
            self._wakeup_event.set()
            dispatcher_thread = self._dispatcher_thread
            audit_thread = self._audit_thread
            self._running = False

        if dispatcher_thread is not None and dispatcher_thread.is_alive():
            dispatcher_thread.join(timeout=timeout)
        if audit_thread is not None and audit_thread.is_alive():
            audit_thread.join(timeout=timeout)

        with self._lock:
            self._dispatcher_thread = None
            self._audit_thread = None

    def enqueue_order(self, order_id: str) -> None:
        """Enqueue an order ID for asynchronous lifecycle progression."""
        if not order_id or not order_id.strip():
            raise ValueError("order_id must be non-empty.")
        self._queue.enqueue(order_id)
        self._wakeup_event.set()

    def _dispatcher_loop(self) -> None:
        """Dequeue orders and advance status up to auto_terminal_status."""
        while not self._stop_event.is_set():
            order_id = self._queue.dequeue_if_available()
            if order_id is None:
                self._wakeup_event.wait(timeout=0.05)
                self._wakeup_event.clear()
                continue

            if self._step_delay_seconds > 0.0:
                if self._stop_event.wait(timeout=self._step_delay_seconds):
                    break

            next_status = self._store.advance_order_status(order_id)
            if next_status is None:
                continue

            self._audit_queue.put(
                {
                    "order_id": order_id,
                    "status": next_status,
                    "timestamp": round(time.time(), 3),
                    "worker": "Order-Dispatcher",
                }
            )
            if next_status == self._auto_terminal_status:
                with self._lock:
                    self._processed_orders += 1
            else:
                self._queue.enqueue(order_id)
                self._wakeup_event.set()

    def _audit_loop(self) -> None:
        """Drain audit events onto bounded in-memory audit log."""
        while not self._stop_event.is_set() or not self._audit_queue.empty():
            try:
                entry = self._audit_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            with self._lock:
                self._audit_log.append(entry)
                if len(self._audit_log) > self._MAX_AUDIT_ENTRIES:
                    self._audit_log = self._audit_log[
                        -self._MAX_AUDIT_ENTRIES :
                    ]

    def get_status(self) -> dict[str, Any]:
        """Return thread health, queue depth, and recent audit entries."""
        with self._lock:
            dispatcher_alive = (
                self._dispatcher_thread is not None
                and self._dispatcher_thread.is_alive()
            )
            audit_alive = (
                self._audit_thread is not None
                and self._audit_thread.is_alive()
            )
            return {
                "running": self._running,
                "threads": {
                    "Order-Dispatcher": dispatcher_alive,
                    "Audit-Logger": audit_alive,
                },
                "queue_size": self._queue.size(),
                "queued_orders": self._queue.snapshot(),
                "processed_orders": self._processed_orders,
                "audit_log_count": len(self._audit_log),
                "recent_audits": list(self._audit_log[-20:]),
            }
