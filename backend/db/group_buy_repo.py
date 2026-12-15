"""SQLite repository for Group-Buy Factory Drops ('Squad Deals').

Isolated from ``DatabaseManager`` to preserve single-responsibility design
and keep Lab 5 Pylint cohesion metrics high.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any

from backend.db.database import DatabaseManager
from backend.domain.group_buy import (
    GroupBuyCampaign,
    SquadDropSpec,
    SquadMember,
)
from backend.resilience.exceptions import ResourceNotFoundError, SquadDropError

_SQUAD_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS squad_drops (
    drop_id TEXT PRIMARY KEY,
    sku TEXT NOT NULL,
    title TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    original_cents INTEGER NOT NULL,
    base_cents INTEGER NOT NULL,
    max_slots INTEGER NOT NULL DEFAULT 10,
    expires_epoch INTEGER NOT NULL,
    image_path TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS squad_drop_members (
    drop_id TEXT NOT NULL,
    member_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    is_simulated INTEGER NOT NULL DEFAULT 0,
    joined_at INTEGER NOT NULL,
    PRIMARY KEY (drop_id, member_id),
    FOREIGN KEY (drop_id) REFERENCES squad_drops(drop_id) ON DELETE CASCADE
);
"""

_DEFAULT_DROP_SEEDS: tuple[tuple[str, str, int, tuple[str, ...]], ...] = (
    (
        "SQD-EARBUDS-01",
        "SKU-1001",
        10,
        ("Aisha K.", "Zain M."),
    ),
    (
        "SQD-CHARGER-02",
        "SKU-1002",
        10,
        ("Bilal R.", "Hina S.", "Omar T.", "Sana A."),
    ),
    (
        "SQD-MAGSAFE-03",
        "SKU-1003",
        10,
        (
            "Usman F.",
            "Nadia H.",
            "Tariq B.",
            "Maha Z.",
            "Fahad N.",
            "Zoya P.",
            "Hamza D.",
        ),
    ),
    (
        "SQD-PROBE-04",
        "SKU-1010",
        10,
        ("Kiran L.", "Saad Q.", "Rabia W."),
    ),
    (
        "SQD-CLEANSER-05",
        "SKU-1025",
        10,
        ("Imran J.", "Ayesha V.", "Danish C.", "Noor E.", "Salman G."),
    ),
    (
        "SQD-CUBE-06",
        "SKU-1044",
        10,
        ("Maryam I.", "Ali Y."),
    ),
)


@dataclass(frozen=True)
class NewDropRecord:
    """Immutable payload for creating a persistent Squad Drop."""

    drop_id: str
    sku: str
    title: str
    manufacturer: str
    original_cents: int
    base_cents: int
    max_slots: int
    expires_epoch: int
    image_path: str
    creator_id: str
    creator_name: str


class GroupBuyRepository:
    """Thread-safe SQLite store backing Group-Buy Factory Drops."""

    def __init__(self, db_path: Path | str) -> None:
        """Initialize repository and ensure squad tables exist."""
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.init_schema()

    @contextmanager
    def _connection(
        self,
        write: bool = False,
    ) -> Iterator[sqlite3.Connection]:
        """Yield a WAL SQLite connection with commit/rollback/close."""
        conn = sqlite3.connect(str(self._db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        if write:
            self._lock.acquire()
        try:
            yield conn
        except Exception:
            conn.rollback()
            raise
        else:
            if write:
                conn.commit()
        finally:
            conn.close()
            if write:
                self._lock.release()

    def init_schema(self) -> None:
        """Create squad_drops and squad_drop_members tables idempotently."""
        with self._connection(write=True) as conn:
            conn.executescript(_SQUAD_SCHEMA_SQL)

    def _hydrate_campaign(
        self,
        conn: sqlite3.Connection,
        row: sqlite3.Row,
    ) -> GroupBuyCampaign:
        member_rows = conn.execute(
            """
            SELECT member_id, display_name, is_simulated, joined_at
            FROM squad_drop_members
            WHERE drop_id = ?
            ORDER BY joined_at ASC, member_id ASC
            """,
            (str(row["drop_id"]),),
        ).fetchall()
        members = tuple(
            SquadMember(
                member_id=str(m["member_id"]),
                display_name=str(m["display_name"]),
                joined_at=int(m["joined_at"]),
                is_simulated=bool(m["is_simulated"]),
            )
            for m in member_rows
        )
        spec = SquadDropSpec(
            drop_id=str(row["drop_id"]),
            sku=str(row["sku"]),
            title=str(row["title"]),
            manufacturer=str(row["manufacturer"]),
            original_cents=int(row["original_cents"]),
            base_cents=int(row["base_cents"]),
            max_slots=int(row["max_slots"]),
            expires_epoch=int(row["expires_epoch"]),
            image_path=str(row["image_path"]),
        )
        return GroupBuyCampaign(spec=spec, initial_members=members)

    def seed_default_drops(self, catalog_db: DatabaseManager) -> int:
        """Idempotently seed realistic live factory squad drops."""
        with self._connection(write=True) as conn:
            existing_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM squad_drops"
            ).fetchone()
            if existing_row is not None and int(existing_row["cnt"]) > 0:
                return 0

            now = int(time.time())
            expires = now + 18 * 3600
            inserted = 0
            for drop_id, sku, max_slots, roster in _DEFAULT_DROP_SEEDS:
                prod = catalog_db.get_product(sku)
                if prod is None:
                    continue
                conn.execute(
                    """
                    INSERT INTO squad_drops (
                        drop_id, sku, title, manufacturer, original_cents,
                        base_cents, max_slots, expires_epoch, image_path,
                        created_by, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        drop_id,
                        sku,
                        str(prod["title"]),
                        str(prod["manufacturer"]),
                        int(prod["original_cents"]),
                        int(prod["effective_cents"]),
                        max_slots,
                        expires,
                        str(prod["image_path"]),
                        "factory-host",
                        now,
                    ),
                )
                for idx, name in enumerate(roster, start=1):
                    conn.execute(
                        """
                        INSERT INTO squad_drop_members (
                            drop_id, member_id, display_name,
                            is_simulated, joined_at
                        ) VALUES (?, ?, ?, 1, ?)
                        """,
                        (
                            drop_id,
                            f"seed-{drop_id.lower()}-{idx}",
                            name,
                            now - (len(roster) - idx) * 90,
                        ),
                    )
                inserted += 1
            return inserted

    def list_drops(
        self,
        viewer_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return all active Squad Drops sorted by member momentum."""
        with self._connection(write=False) as conn:
            rows = conn.execute(
                """
                SELECT * FROM squad_drops
                ORDER BY created_at DESC, drop_id ASC
                """
            ).fetchall()
            campaigns = [self._hydrate_campaign(conn, row) for row in rows]
        serialized = [c.to_dict(viewer_id=viewer_id) for c in campaigns]
        serialized.sort(
            key=lambda item: (
                item["is_full"],
                -int(item["member_count"]),
                str(item["drop_id"]),
            )
        )
        return serialized

    def get_campaign(self, drop_id: str) -> GroupBuyCampaign:
        """Load a single GroupBuyCampaign or raise ResourceNotFoundError."""
        with self._connection(write=False) as conn:
            row = conn.execute(
                "SELECT * FROM squad_drops WHERE drop_id = ?",
                (drop_id,),
            ).fetchone()
            if row is None:
                raise ResourceNotFoundError(
                    f"Squad Drop '{drop_id}' not found."
                )
            return self._hydrate_campaign(conn, row)

    def create_drop(self, record: NewDropRecord) -> dict[str, Any]:
        """Persist a new Squad Drop and auto-join its creator as Member #1."""
        now = int(time.time())
        with self._connection(write=True) as conn:
            conn.execute(
                """
                INSERT INTO squad_drops (
                    drop_id, sku, title, manufacturer, original_cents,
                    base_cents, max_slots, expires_epoch, image_path,
                    created_by, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.drop_id,
                    record.sku,
                    record.title,
                    record.manufacturer,
                    record.original_cents,
                    record.base_cents,
                    record.max_slots,
                    record.expires_epoch,
                    record.image_path,
                    record.creator_id,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO squad_drop_members (
                    drop_id, member_id, display_name, is_simulated, joined_at
                ) VALUES (?, ?, ?, 0, ?)
                """,
                (
                    record.drop_id,
                    record.creator_id,
                    record.creator_name,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM squad_drops WHERE drop_id = ?",
                (record.drop_id,),
            ).fetchone()
            if row is None:
                raise ResourceNotFoundError(
                    f"Squad Drop '{record.drop_id}' failed to persist."
                )
            campaign = self._hydrate_campaign(conn, row)
        return campaign.to_dict(viewer_id=record.creator_id)

    def join_drop_atomic(
        self,
        drop_id: str,
        member_id: str,
        display_name: str,
        is_simulated: bool = False,
    ) -> dict[str, Any]:
        """Atomically validate and insert one squad slot under write lock."""
        with self._connection(write=True) as conn:
            row = conn.execute(
                "SELECT * FROM squad_drops WHERE drop_id = ?",
                (drop_id,),
            ).fetchone()
            if row is None:
                raise ResourceNotFoundError(
                    f"Squad Drop '{drop_id}' not found."
                )
            campaign = self._hydrate_campaign(conn, row)
            member = campaign.join_member(
                member_id=member_id,
                display_name=display_name,
                is_simulated=is_simulated,
            )
            try:
                conn.execute(
                    """
                    INSERT INTO squad_drop_members (
                        drop_id, member_id, display_name,
                        is_simulated, joined_at
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        drop_id,
                        member.member_id,
                        member.display_name,
                        1 if member.is_simulated else 0,
                        member.joined_at,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise SquadDropError(
                    "You have already joined this Factory Squad Drop."
                ) from exc
            updated = self._hydrate_campaign(conn, row)
        return updated.to_dict(viewer_id=member_id)
