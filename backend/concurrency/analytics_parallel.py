"""Multiprocessing analytics and thread-vs-process benchmark (Lab 7)."""

from __future__ import annotations

from collections.abc import Sequence
import multiprocessing
import threading
import time
from typing import TYPE_CHECKING, Any

from backend.domain.functional_pipeline import ProductSnapshot

if TYPE_CHECKING:
    from multiprocessing.queues import Queue as MpQueue
    from multiprocessing.sharedctypes import Synchronized
    from multiprocessing.synchronize import Lock as MpLock


def _cpu_loop_worker(iterations: int) -> int:
    """Top-level CPU-bound loop worker picklable under spawn."""
    acc = 0
    for idx in range(iterations):
        acc += (idx * 3 + 1) % 97
    return acc


def _shared_counter_worker(
    shared_val: Synchronized[int],
    lock: MpLock,
    count: int,
) -> None:
    """Increment shared Value('i', 0) under Lock across spawned processes."""
    for _ in range(count):
        with lock:
            shared_val.value += 1


def _score_batch_worker(
    batch: list[ProductSnapshot],
    result_queue: MpQueue[list[dict[str, Any]]],
) -> None:
    """Score a batch of ProductSnapshot records and push results to Queue."""
    scored: list[dict[str, Any]] = []
    for item in batch:
        discount_pct = (
            round(
                ((item.original_cents - item.effective_cents)
                 / item.original_cents)
                * 100.0,
                2,
            )
            if item.original_cents > 0
            else 0.0
        )
        popularity = item.sold_count * item.rating
        flash_bonus = 50.0 if item.is_flash_deal else 0.0
        score = round(popularity + discount_pct * 10.0 + flash_bonus, 2)
        scored.append(
            {
                "sku": item.sku,
                "title": item.title,
                "category": item.category,
                "effective_cents": item.effective_cents,
                "discount_pct": discount_pct,
                "is_flash_deal": item.is_flash_deal,
                "score": score,
            }
        )
    result_queue.put(scored)


def parallel_score_catalog(
    products: Sequence[ProductSnapshot],
    workers: int = 2,
) -> list[dict[str, Any]]:
    """Score catalog products in parallel using spawn multiprocessing Queue."""
    if workers < 1:
        raise ValueError("workers must be at least 1.")
    if not products:
        return []

    items = list(products)
    worker_count = min(workers, len(items))
    chunks: list[list[ProductSnapshot]] = [[] for _ in range(worker_count)]
    for idx, product in enumerate(items):
        chunks[idx % worker_count].append(product)

    ctx = multiprocessing.get_context("spawn")
    result_queue: MpQueue[list[dict[str, Any]]] = ctx.Queue()
    processes = [
        ctx.Process(
            target=_score_batch_worker,
            args=(chunk, result_queue),
        )
        for chunk in chunks
    ]

    for proc in processes:
        proc.start()

    combined: list[dict[str, Any]] = []
    for _ in processes:
        combined.extend(result_queue.get(timeout=15.0))

    for proc in processes:
        proc.join(timeout=10.0)

    combined.sort(
        key=lambda entry: (-float(entry["score"]), str(entry["sku"]))
    )
    return combined


def run_thread_vs_process_benchmark(
    cpu_iterations: int = 3_000_000,
    counter_per_process: int = 100_000,
) -> dict[str, Any]:
    """Compare 2 threads vs 2 spawned processes and verify 200k IPC counter."""
    if cpu_iterations < 0 or counter_per_process < 0:
        raise ValueError("Benchmark iteration counts must be non-negative.")

    thread_start = time.perf_counter()
    threads = [
        threading.Thread(target=_cpu_loop_worker, args=(cpu_iterations,))
        for _ in range(2)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    thread_elapsed = time.perf_counter() - thread_start

    ctx = multiprocessing.get_context("spawn")

    proc_start = time.perf_counter()
    cpu_procs = [
        ctx.Process(target=_cpu_loop_worker, args=(cpu_iterations,))
        for _ in range(2)
    ]
    for proc in cpu_procs:
        proc.start()
    for proc in cpu_procs:
        proc.join(timeout=30.0)
    process_elapsed = time.perf_counter() - proc_start

    shared_val = ctx.Value("i", 0)
    ipc_lock = ctx.Lock()
    ipc_start = time.perf_counter()
    ipc_procs = [
        ctx.Process(
            target=_shared_counter_worker,
            args=(shared_val, ipc_lock, counter_per_process),
        )
        for _ in range(2)
    ]
    for proc in ipc_procs:
        proc.start()
    for proc in ipc_procs:
        proc.join(timeout=30.0)
    ipc_elapsed = time.perf_counter() - ipc_start

    return {
        "start_method": "spawn",
        "cpu_iterations_per_worker": cpu_iterations,
        "thread_seconds": round(thread_elapsed, 4),
        "process_seconds": round(process_elapsed, 4),
        "ipc_counter": int(shared_val.value),
        "expected_counter": 2 * counter_per_process,
        "ipc_seconds": round(ipc_elapsed, 4),
    }
