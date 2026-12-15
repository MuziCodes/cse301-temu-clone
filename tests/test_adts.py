"""Black-box acceptance tests for Track C Custom ADTs (Lab 8)."""

import unittest

from backend.adt.queue_adt import OrderQueue
from backend.adt.sparse_matrix_adt import SparseMatrix
from backend.adt.stack_adt import CartUndoRedoManager, Stack


class TestStackAndUndoRedo(unittest.TestCase):
    """Tests for Stack and CartUndoRedoManager ADTs."""

    def test_stack_operations_and_empty_errors(self) -> None:
        stack: Stack[str] = Stack()
        self.assertTrue(stack.is_empty())
        self.assertEqual(stack.size(), 0)
        with self.assertRaises(IndexError):
            stack.pop()
        with self.assertRaises(IndexError):
            stack.peek()

        stack.push("a")
        stack.push("b")
        self.assertFalse(stack.is_empty())
        self.assertEqual(stack.size(), 2)
        self.assertEqual(stack.peek(), "b")
        self.assertEqual(stack.to_list(), ["a", "b"])
        self.assertEqual(stack.pop(), "b")
        self.assertEqual(stack.pop(), "a")
        self.assertTrue(stack.is_empty())

        stack.push("x")
        stack.clear()
        self.assertTrue(stack.is_empty())
        self.assertEqual(stack.size(), 0)

    def test_cart_undo_redo_manager(self) -> None:
        mgr = CartUndoRedoManager()
        self.assertEqual(mgr.undo_depth(), 0)
        self.assertEqual(mgr.redo_depth(), 0)
        self.assertIsNone(mgr.undo(("s0",)))
        self.assertIsNone(mgr.redo(("s0",)))

        mgr.record_state(("s0",))
        mgr.record_state(("s1",))
        self.assertEqual(mgr.undo_depth(), 2)
        self.assertEqual(mgr.redo_depth(), 0)

        prev = mgr.undo(("s2",))
        self.assertEqual(prev, ("s1",))
        self.assertEqual(mgr.undo_depth(), 1)
        self.assertEqual(mgr.redo_depth(), 1)

        nxt = mgr.redo(("s1",))
        self.assertEqual(nxt, ("s2",))
        self.assertEqual(mgr.undo_depth(), 2)
        self.assertEqual(mgr.redo_depth(), 0)

        mgr.undo(("s2",))
        self.assertEqual(mgr.redo_depth(), 1)
        mgr.record_state(("s1-branch",))
        self.assertEqual(mgr.redo_depth(), 0)
        info = mgr.inspect()
        self.assertIsInstance(info, dict)


class TestOrderQueue(unittest.TestCase):
    """Tests for thread-safe FIFO OrderQueue ADT."""

    def test_fifo_and_observers(self) -> None:
        q: OrderQueue[str] = OrderQueue()
        self.assertTrue(q.is_empty())
        self.assertEqual(q.size(), 0)
        self.assertIsNone(q.dequeue_if_available())
        with self.assertRaises(IndexError):
            q.dequeue()
        with self.assertRaises(IndexError):
            q.peek()

        q.enqueue("ORD-1")
        q.enqueue("ORD-2")
        q.enqueue("ORD-3")
        self.assertFalse(q.is_empty())
        self.assertEqual(q.size(), 3)
        self.assertEqual(q.peek(), "ORD-1")
        self.assertEqual(q.snapshot(), ["ORD-1", "ORD-2", "ORD-3"])
        self.assertEqual(q.dequeue(), "ORD-1")
        self.assertEqual(q.dequeue_if_available(), "ORD-2")
        self.assertEqual(q.size(), 1)
        q.clear()
        self.assertTrue(q.is_empty())


class TestSparseMatrix(unittest.TestCase):
    """Tests for COO/CSR SparseMatrix ADT and recommendations."""

    def test_bounds_zero_deletion_and_formats(self) -> None:
        with self.assertRaises(ValueError):
            SparseMatrix(0, 3)
        with self.assertRaises(ValueError):
            SparseMatrix(3, 0)

        m = SparseMatrix(3, 4)
        with self.assertRaises(IndexError):
            m.set(3, 0, 1.0)
        with self.assertRaises(IndexError):
            m.get(-1, 0)

        m.set(0, 1, 5.0)
        m.set(0, 3, 2.0)
        m.set(2, 0, 4.0)
        self.assertEqual(m.get(0, 1), 5.0)
        self.assertEqual(m.get(1, 1), 0.0)
        self.assertEqual(m.non_zero_count(), 3)
        self.assertAlmostEqual(m.density(), 3 / 12)

        m.set(0, 3, 0.0)
        self.assertEqual(m.non_zero_count(), 2)
        self.assertEqual(m.get(0, 3), 0.0)

        dense = m.to_dense()
        self.assertEqual(
            dense,
            [
                [0.0, 5.0, 0.0, 0.0],
                [0.0, 0.0, 0.0, 0.0],
                [4.0, 0.0, 0.0, 0.0],
            ],
        )

        rows, cols, vals = m.to_coo()
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(cols), 2)
        self.assertEqual(len(vals), 2)

        row_ptr, col_idx, csr_vals = m.to_csr()
        self.assertEqual(len(row_ptr), 4)
        self.assertEqual(row_ptr, [0, 1, 1, 2])
        self.assertEqual(col_idx, [1, 0])
        self.assertEqual(csr_vals, [5.0, 4.0])

    def test_transpose_add_and_recommendations(self) -> None:
        a = SparseMatrix(2, 3)
        a.set(0, 0, 5.0)
        a.set(0, 1, 4.0)
        a.set(1, 0, 5.0)
        a.set(1, 1, 4.0)
        a.set(1, 2, 5.0)

        t = a.transpose()
        self.assertEqual(t.get(1, 0), 4.0)
        self.assertEqual(t.get(2, 1), 5.0)

        b = SparseMatrix(2, 3)
        b.set(0, 1, 1.0)
        c = a.add(b)
        self.assertEqual(c.get(0, 1), 5.0)
        self.assertEqual(a.get(0, 1), 4.0)

        with self.assertRaises(ValueError):
            a.add(SparseMatrix(3, 2))

        self.assertAlmostEqual(a.cosine_similarity(0, 0), 1.0)
        self.assertGreater(a.cosine_similarity(0, 1), 0.7)

        z = SparseMatrix(3, 3)
        z.set(0, 0, 5.0)
        self.assertEqual(z.cosine_similarity(0, 2), 0.0)
        with self.assertRaises(IndexError):
            z.cosine_similarity(0, 9)

        recs = a.recommend_columns_for_row(0, top_k=5)
        self.assertTrue(any(col == 2 for col, _ in recs))
        self.assertEqual(z.recommend_columns_for_row(2, top_k=5), [])


if __name__ == "__main__":
    unittest.main()
