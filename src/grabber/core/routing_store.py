"""SQLite-backed routing store: doctor-cache + fetch-history in one file.

Path resolution: env `GRABBER_ROUTING_DB` overrides; otherwise the per-OS state
dir via platformdirs (`~/.local/state/grabber` on Linux,
`%LOCALAPPDATA%\\grabber` on Windows), created lazily. Schema is created lazily
via `CREATE TABLE IF NOT EXISTS` on first connection.
"""

import os
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path

from platformdirs import user_state_path

from grabber.core.types import Engine

_SCHEMA = """
CREATE TABLE IF NOT EXISTS domain_route (
    domain TEXT PRIMARY KEY,
    preferred_engine TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fetch_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL,
    engine TEXT NOT NULL,
    ok INTEGER NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    ts TEXT NOT NULL
);
"""


def default_db_path() -> Path:
    """Resolve the routing.db path: env override, else the per-OS state dir."""
    env_override = os.environ.get("GRABBER_ROUTING_DB")
    if env_override:
        return Path(env_override)
    return user_state_path("grabber") / "routing.db"


class RoutingStore:
    """Persists doctor-cache preferences and fetch history for domains.

    Thread-safe: the MCP server (FastMCP) dispatches sync tools onto an
    arbitrary worker thread, so the process-wide store outlives the thread
    that created it. The connection is therefore opened with
    `check_same_thread=False` and every statement is serialized under `_lock`.
    """

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else default_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        with self._lock:
            self._conn.executescript(_SCHEMA)
            self._conn.commit()

    def record_result(self, domain: str, engine: Engine, ok: bool, reason: str = "") -> None:
        """Append one fetch attempt outcome to the history table."""
        with self._lock:
            self._conn.execute(
                "INSERT INTO fetch_history (domain, engine, ok, reason, ts) VALUES (?, ?, ?, ?, ?)",
                (domain, engine.value, int(ok), reason, datetime.now(UTC).isoformat()),
            )
            self._conn.commit()

    def get_preferred_engine(self, domain: str) -> Engine | None:
        """Return the cached preferred engine for `domain`, if any."""
        with self._lock:
            row = self._conn.execute(
                "SELECT preferred_engine FROM domain_route WHERE domain = ?", (domain,)
            ).fetchone()
        return Engine(row[0]) if row else None

    def rank_engines(self, domain: str, engines: list[Engine]) -> list[Engine]:
        """Order `engines` best-first for `domain` from fetch history.

        Net score = (#ok - #fail) over the most recent attempts for the
        domain; engines without history keep their default relative order
        (stable sort on score 0). This is the single ordering source — the
        `domain_route` table is only a denormalized last-success record.
        """
        with self._lock:
            rows = self._conn.execute(
                "SELECT engine, ok FROM fetch_history WHERE domain = ? ORDER BY id DESC LIMIT 50",
                (domain,),
            ).fetchall()
        scores: dict[str, int] = {}
        for engine_value, ok in rows:
            scores[engine_value] = scores.get(engine_value, 0) + (1 if ok else -1)
        return sorted(engines, key=lambda engine: -scores.get(engine.value, 0))

    def set_preferred_engine(self, domain: str, engine: Engine) -> None:
        """Upsert the preferred engine for `domain`."""
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO domain_route (domain, preferred_engine, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(domain) DO UPDATE SET
                    preferred_engine = excluded.preferred_engine,
                    updated_at = excluded.updated_at
                """,
                (domain, engine.value, datetime.now(UTC).isoformat()),
            )
            self._conn.commit()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            self._conn.close()

    def __enter__(self) -> "RoutingStore":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


_default_store: RoutingStore | None = None


def get_default_store() -> RoutingStore:
    """Return a process-wide singleton store (one connection, not per-call)."""
    global _default_store
    if _default_store is None:
        _default_store = RoutingStore()
    return _default_store
