"""Thread-safe FIFO OrderQueue Abstract Data Type (Lab 8).

Explicit ADT operation classification:
- Creator: constructs a new OrderQueue instance.
- Mutator: modifies queue contents (enqueue, dequeue, dequeue_if_available,
  clear).
- Observer: reads queue state without mutation (peek, is_empty, size,
  snapshot).
"""

from collections import deque
import threading
from typing import Generic, TypeVar

T = TypeVar("T")


class OrderQueue(Generic[T]):
    """Thread-safe FIFO queue backed by collections.deque and threading.Lock.

    Operations:
    - Creator: ``__init__``
    - Mutators: ``enqueue``, ``dequeue``, ``dequeue_if_available``, ``clear``
    - Observers: ``peek``, ``is_empty``, ``size``, ``snapshot``
    """

    def __init__(self) -> None:
        """Creator: initialize an empty thread-safe FIFO queue."""
        self._items: deque[T] = deque()
        self._lock = threading.Lock()

    def enqueue(self, item: T) -> None:
        """Mutator: append ``item`` to the tail of the queue."""
        with self._lock:
            self._items.append(item)

    def dequeue(self) -> T:
        """Mutator: remove and return the head item; raise IndexError if empty.
        """
        with self._lock:
            if not self._items:
                raise IndexError("Cannot dequeue from an empty OrderQueue.")
            return self._items.popleft()

    def dequeue_if_available(self) -> T | None:
        """Mutator: pop head item if non-empty, otherwise return None."""
        with self._lock:
            if not self._items:
                return None
            return self._items.popleft()

    def clear(self) -> None:
        """Mutator: remove all queued items."""
        with self._lock:
            self._items.clear()

    def peek(self) -> T:
        """Observer: return the head item without removing it."""
        with self._lock:
            if not self._items:
                raise IndexError("Cannot peek an empty OrderQueue.")
            return self._items[0]

    def is_empty(self) -> bool:
        """Observer: return True when the queue contains no items."""
        with self._lock:
            return len(self._items) == 0

    def size(self) -> int:
        """Observer: return the current queue length."""
        with self._lock:
            return len(self._items)

    def snapshot(self) -> list[T]:
        """Observer: return a point-in-time list copy ordered head-to-tail."""
        with self._lock:
            return list(self._items)
