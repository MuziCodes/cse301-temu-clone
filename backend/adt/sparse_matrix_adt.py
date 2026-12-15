"""SparseMatrix Abstract Data Type with COO/CSR export and CF helpers (Lab 8).

Explicit ADT operation classification:
- Creator: constructs a new SparseMatrix instance (``__init__``).
- Mutator: updates or deletes matrix entries in place (``set``).
- Observer: inspects entries, dimensions, formats, and similarities
  (``rows``, ``cols``, ``get``, ``non_zero_count``, ``density``, ``to_dense``,
  ``to_coo``, ``to_csr``, ``cosine_similarity``,
  ``recommend_columns_for_row``).
- Producer: returns a new SparseMatrix derived from existing matrices
  (``transpose``, ``add``).
"""

import math


class SparseMatrix:
    """Dictionary-of-Keys SparseMatrix supporting COO/CSR and recommendations.

    Operations:
    - Creator: ``__init__``
    - Mutator: ``set``
    - Observers: ``rows``, ``cols``, ``get``, ``non_zero_count``, ``density``,
      ``to_dense``, ``to_coo``, ``to_csr``, ``cosine_similarity``,
      ``recommend_columns_for_row``
    - Producers: ``transpose``, ``add``
    """

    def __init__(self, rows: int, cols: int) -> None:
        """Creator: initialize a ``rows x cols`` sparse matrix."""
        if rows <= 0 or cols <= 0:
            raise ValueError("SparseMatrix dimensions must be positive.")
        self._rows = rows
        self._cols = cols
        self._entries: dict[tuple[int, int], float] = {}

    @property
    def rows(self) -> int:
        """Observer: return number of rows."""
        return self._rows

    @property
    def cols(self) -> int:
        """Observer: return number of columns."""
        return self._cols

    def _validate_coords(self, row: int, col: int) -> None:
        """Observer helper: validate row and column indices."""
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise IndexError(
                f"Coordinates ({row}, {col}) out of bounds for "
                f"{self._rows}x{self._cols} SparseMatrix."
            )

    def _validate_row(self, row: int) -> None:
        """Observer helper: validate row index."""
        if not 0 <= row < self._rows:
            raise IndexError(
                f"Row {row} out of bounds for {self._rows} rows."
            )

    def set(self, row: int, col: int, value: float) -> None:
        """Mutator: set entry at ``(row, col)``; remove entry if zero."""
        self._validate_coords(row, col)
        numeric = float(value)
        if numeric == 0.0:
            self._entries.pop((row, col), None)
        else:
            self._entries[(row, col)] = numeric

    def get(self, row: int, col: int) -> float:
        """Observer: return stored value at ``(row, col)`` or ``0.0``."""
        self._validate_coords(row, col)
        return self._entries.get((row, col), 0.0)

    def non_zero_count(self) -> int:
        """Observer: return number of stored non-zero entries."""
        return len(self._entries)

    def density(self) -> float:
        """Observer: return ratio of non-zero entries to total cells."""
        return len(self._entries) / (self._rows * self._cols)

    def to_dense(self) -> list[list[float]]:
        """Observer: materialize a dense 2D list representation."""
        dense = [[0.0] * self._cols for _ in range(self._rows)]
        for (row, col), val in self._entries.items():
            dense[row][col] = val
        return dense

    def to_coo(self) -> tuple[list[int], list[int], list[float]]:
        """Observer: export sorted Coordinate (COO) lists."""
        rows: list[int] = []
        cols: list[int] = []
        vals: list[float] = []
        for (row, col) in sorted(self._entries):
            rows.append(row)
            cols.append(col)
            vals.append(self._entries[(row, col)])
        return rows, cols, vals

    def to_csr(self) -> tuple[list[int], list[int], list[float]]:
        """Observer: export Compressed Sparse Row (CSR) representation."""
        row_ptr = [0] * (self._rows + 1)
        col_indices: list[int] = []
        values: list[float] = []
        for (row, col) in sorted(self._entries):
            row_ptr[row + 1] += 1
            col_indices.append(col)
            values.append(self._entries[(row, col)])
        for idx in range(1, len(row_ptr)):
            row_ptr[idx] += row_ptr[idx - 1]
        return row_ptr, col_indices, values

    def transpose(self) -> "SparseMatrix":
        """Producer: return a new transposed ``cols x rows`` SparseMatrix."""
        transposed = SparseMatrix(self._cols, self._rows)
        for (row, col), val in self._entries.items():
            transposed.set(col, row, val)
        return transposed

    def add(self, other: "SparseMatrix") -> "SparseMatrix":
        """Producer: return a new SparseMatrix equal to ``self + other``."""
        if self._rows != other.rows or self._cols != other.cols:
            raise ValueError(
                "Matrix dimensions must match for SparseMatrix addition."
            )
        result = SparseMatrix(self._rows, self._cols)
        for (row, col), val in self._entries.items():
            result.set(row, col, val)
        for row, col, val in zip(*other.to_coo()):
            result.set(row, col, result.get(row, col) + val)
        return result

    def _row_entries(self, row_idx: int) -> dict[int, float]:
        """Observer helper: collect ``{col: value}`` map for a single row."""
        return {
            col: val
            for (row, col), val in self._entries.items()
            if row == row_idx
        }

    def cosine_similarity(self, row_a: int, row_b: int) -> float:
        """Observer: compute cosine similarity between two row vectors."""
        self._validate_row(row_a)
        self._validate_row(row_b)
        vec_a = self._row_entries(row_a)
        vec_b = self._row_entries(row_b)
        if not vec_a or not vec_b:
            return 0.0
        dot = sum(
            val * vec_b[col] for col, val in vec_a.items() if col in vec_b
        )
        norm_a = math.sqrt(sum(val * val for val in vec_a.values()))
        norm_b = math.sqrt(sum(val * val for val in vec_b.values()))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    def recommend_columns_for_row(
        self, row_idx: int, top_k: int = 6
    ) -> list[tuple[int, float]]:
        """Observer: recommend unseen columns via user-user cosine CF."""
        self._validate_row(row_idx)
        if top_k <= 0:
            return []
        target_vec = self._row_entries(row_idx)
        if not target_vec:
            return []

        weighted_sums: dict[int, float] = {}
        sim_totals: dict[int, float] = {}

        for other_row in range(self._rows):
            if other_row == row_idx:
                continue
            sim = self.cosine_similarity(row_idx, other_row)
            if sim <= 0.0:
                continue
            for col, val in self._row_entries(other_row).items():
                if col in target_vec:
                    continue
                weighted_sums[col] = weighted_sums.get(col, 0.0) + sim * val
                sim_totals[col] = sim_totals.get(col, 0.0) + sim

        scored = [
            (col, total_weight / sim_totals[col])
            for col, total_weight in weighted_sums.items()
            if sim_totals[col] > 0.0
        ]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored[:top_k]
