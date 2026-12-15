"""Stack ADT and CartUndoRedoManager implementation (Lab 8).

Explicit ADT operation classification:
- Creator: constructs a new Stack or CartUndoRedoManager instance.
- Mutator: modifies internal stack state (push, pop, clear, record_state,
  undo, redo).
- Observer: inspects state without mutation (peek, is_empty, size, to_list,
  undo_depth, redo_depth, can_undo, can_redo, inspect).
- Producer: N/A (all operations are Creators, Mutators, or Observers).
"""

from typing import Any, Generic, TypeVar

T = TypeVar("T")
SnapshotT = TypeVar("SnapshotT", default=Any)


class Stack(Generic[T]):
    """Generic LIFO Stack Abstract Data Type.

    Operations:
    - Creator: ``__init__``
    - Mutators: ``push``, ``pop``, ``clear``
    - Observers: ``peek``, ``is_empty``, ``size``, ``to_list``
    """

    def __init__(self) -> None:
        """Creator: initialize an empty LIFO stack."""
        self._items: list[T] = []

    def push(self, item: T) -> None:
        """Mutator: push ``item`` onto the top of the stack."""
        self._items.append(item)

    def pop(self) -> T:
        """Mutator: remove and return the top item; raise IndexError if empty.
        """
        if not self._items:
            raise IndexError("Cannot pop from an empty Stack.")
        return self._items.pop()

    def clear(self) -> None:
        """Mutator: remove all items from the stack."""
        self._items.clear()

    def peek(self) -> T:
        """Observer: return the top item without removing it."""
        if not self._items:
            raise IndexError("Cannot peek an empty Stack.")
        return self._items[-1]

    def is_empty(self) -> bool:
        """Observer: return True when the stack holds zero items."""
        return len(self._items) == 0

    def size(self) -> int:
        """Observer: return the number of items in the stack."""
        return len(self._items)

    def to_list(self) -> list[T]:
        """Observer: return a shallow list copy ordered bottom-to-top."""
        return list(self._items)


class CartUndoRedoManager(Generic[SnapshotT]):
    """Dual-stack undo/redo state manager for immutable cart snapshots.

    Operations:
    - Creator: ``__init__``
    - Mutators: ``record_state``, ``undo``, ``redo``, ``clear``
    - Observers: ``undo_depth``, ``redo_depth``, ``can_undo``, ``can_redo``,
      ``inspect``
    """

    def __init__(self) -> None:
        """Creator: initialize empty undo and redo stacks."""
        self._undo_stack: Stack[SnapshotT] = Stack()
        self._redo_stack: Stack[SnapshotT] = Stack()

    def record_state(self, snapshot: SnapshotT) -> None:
        """Mutator: push prior snapshot onto undo stack and clear redo."""
        self._undo_stack.push(snapshot)
        self._redo_stack.clear()

    def undo(self, current_snapshot: SnapshotT) -> SnapshotT | None:
        """Mutator: revert to the previous snapshot and push current to redo.
        """
        if self._undo_stack.is_empty():
            return None
        previous = self._undo_stack.pop()
        self._redo_stack.push(current_snapshot)
        return previous

    def redo(self, current_snapshot: SnapshotT) -> SnapshotT | None:
        """Mutator: restore the next snapshot and push current to undo."""
        if self._redo_stack.is_empty():
            return None
        nxt = self._redo_stack.pop()
        self._undo_stack.push(current_snapshot)
        return nxt

    def clear(self) -> None:
        """Mutator: reset both undo and redo history stacks."""
        self._undo_stack.clear()
        self._redo_stack.clear()

    def undo_depth(self) -> int:
        """Observer: return number of available undo steps."""
        return self._undo_stack.size()

    def redo_depth(self) -> int:
        """Observer: return number of available redo steps."""
        return self._redo_stack.size()

    def can_undo(self) -> bool:
        """Observer: return True if at least one undo step exists."""
        return not self._undo_stack.is_empty()

    def can_redo(self) -> bool:
        """Observer: return True if at least one redo step exists."""
        return not self._redo_stack.is_empty()

    def inspect(self) -> dict[str, Any]:
        """Observer: return read-only summary of undo/redo stack depths."""
        return {
            "undo_depth": self._undo_stack.size(),
            "redo_depth": self._redo_stack.size(),
            "can_undo": self.can_undo(),
            "can_redo": self.can_redo(),
        }
