"""Black-box acceptance tests for Track C Concurrency Engine (Lab 7)."""

import threading
import time
import unittest

from backend.concurrency.analytics_parallel import (
    parallel_score_catalog,
    run_thread_vs_process_benchmark,
)
from backend.concurrency.order_worker import OrderDispatcher
from backend.domain.functional_pipeline import ProductSnapshot

_TRANSITIONS = {
    "QUEUED": "PROCESSING",
    "PROCESSING": "PACKED",
    "PACKED": "SHIPPED",
    "SHIPPED": "DELIVERED",
}


class _InMemoryOrderStore:
    """Thread-safe in-memory OrderStoreProtocol double for tests."""

    def __init__(self, initial_statuses: dict[str, str]) -> None:
        self._lock = threading.Lock()
        self._statuses = dict(initial_statuses)

    def advance_order_status(self, order_id: str) -> str | None:
        with self._lock:
            current = self._statuses.get(order_id)
            if current is None or current not in _TRANSITIONS:
                return None
            nxt = _TRANSITIONS[current]
            self._statuses[order_id] = nxt
            return nxt

    def get_status(self, order_id: str) -> str | None:
        with self._lock:
            return self._statuses.get(order_id)


def _sample_snapshots() -> list[ProductSnapshot]:
    """Create sample ProductSnapshot records for parallel scoring."""
    return [
        ProductSnapshot(
            sku=f"SKU-{idx}",
            title=f"Product {idx}",
            category="electronics",
            manufacturer="Shenzhen Direct",
            original_cents=2000 + idx * 100,
            base_cents=1200 + idx * 50,
            effective_cents=1000 + idx * 50,
            is_flash_deal=(idx % 2 == 0),
            rating=4.5 + (idx % 5) * 0.1,
            sold_count=100 * (idx + 1),
            stock=25,
            image_path="/assets/products/electronics.svg",
        )
        for idx in range(6)
    ]


class TestOrderDispatcher(unittest.TestCase):
    """Tests for threaded OrderDispatcher and Audit-Logger lifecycle."""

    def test_dispatcher_threads_and_status_progression(self) -> None:
        store = _InMemoryOrderStore(
            {"ORD-1": "QUEUED", "ORD-2": "QUEUED"}
        )
        dispatcher = OrderDispatcher(
            store=store,
            step_delay_seconds=0.02,
            auto_terminal_status="SHIPPED",
        )
        dispatcher.start()
        try:
            active_names = {t.name for t in threading.enumerate()}
            self.assertIn("Order-Dispatcher", active_names)
            self.assertIn("Audit-Logger", active_names)

            dispatcher.enqueue_order("ORD-1")
            dispatcher.enqueue_order("ORD-2")

            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline:
                s1 = store.get_status("ORD-1")
                s2 = store.get_status("ORD-2")
                if s1 == "SHIPPED" and s2 == "SHIPPED":
                    break
                time.sleep(0.02)

            self.assertEqual(store.get_status("ORD-1"), "SHIPPED")
            self.assertEqual(store.get_status("ORD-2"), "SHIPPED")

            status = dispatcher.get_status()
            self.assertIsInstance(status, dict)
        finally:
            dispatcher.stop(timeout=2.0)
            dispatcher.stop(timeout=2.0)


class TestMultiprocessingAnalytics(unittest.TestCase):
    """Tests for spawn multiprocessing scoring and IPC benchmark."""

    def test_parallel_score_catalog(self) -> None:
        products = _sample_snapshots()
        scored = parallel_score_catalog(products, workers=2)
        self.assertEqual(len(scored), len(products))
        skus = {item["sku"] for item in scored}
        self.assertEqual(skus, {p.sku for p in products})

    def test_run_thread_vs_process_benchmark(self) -> None:
        result = run_thread_vs_process_benchmark(
            cpu_iterations=50_000,
            counter_per_process=100_000,
        )
        self.assertIsInstance(result, dict)
        self.assertEqual(result["ipc_counter"], 200_000)
        thread_timings = [
            v
            for k, v in result.items()
            if "thread" in k.lower() and isinstance(v, (int, float))
        ]
        process_timings = [
            v
            for k, v in result.items()
            if "process" in k.lower() and isinstance(v, (int, float))
        ]
        self.assertTrue(thread_timings)
        self.assertTrue(process_timings)
        self.assertGreaterEqual(thread_timings[0], 0.0)
        self.assertGreaterEqual(process_timings[0], 0.0)


if __name__ == "__main__":
    unittest.main()
