"""Small persistent SQLite store for strikes and per-chat allowlists."""

import sqlite3
import threading
from pathlib import Path

DB_PATH = Path("data/profileguard.sqlite3")


class ModerationStore:
    def __init__(self, path: Path = DB_PATH):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.lock = threading.RLock()
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS strikes (
                    chat_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    count INTEGER NOT NULL DEFAULT 0,
                    last_reason TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (chat_id, user_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS allowlist (
                    chat_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    added_by INTEGER NOT NULL,
                    PRIMARY KEY (chat_id, user_id)
                )
            """)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def add_strike(self, chat_id: int, user_id: int, reason: str) -> int:
        with self.lock, self._connect() as db:
            db.execute("""
                INSERT INTO strikes(chat_id,user_id,count,last_reason)
                VALUES(?,?,1,?)
                ON CONFLICT(chat_id,user_id) DO UPDATE SET
                    count=count+1,last_reason=excluded.last_reason,
                    updated_at=CURRENT_TIMESTAMP
            """, (chat_id, user_id, reason[:250]))
            row = db.execute(
                "SELECT count FROM strikes WHERE chat_id=? AND user_id=?",
                (chat_id, user_id),
            ).fetchone()
            return int(row[0])

    def strikes(self, chat_id: int, user_id: int) -> int:
        with self._connect() as db:
            row = db.execute(
                "SELECT count FROM strikes WHERE chat_id=? AND user_id=?",
                (chat_id, user_id),
            ).fetchone()
            return int(row[0]) if row else 0

    def reset_strikes(self, chat_id: int, user_id: int) -> None:
        with self.lock, self._connect() as db:
            db.execute("DELETE FROM strikes WHERE chat_id=? AND user_id=?",
                       (chat_id, user_id))

    def allow(self, chat_id: int, user_id: int, added_by: int) -> None:
        with self.lock, self._connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO allowlist(chat_id,user_id,added_by) VALUES(?,?,?)",
                (chat_id, user_id, added_by),
            )

    def unallow(self, chat_id: int, user_id: int) -> None:
        with self.lock, self._connect() as db:
            db.execute("DELETE FROM allowlist WHERE chat_id=? AND user_id=?",
                       (chat_id, user_id))

    def is_allowed(self, chat_id: int, user_id: int) -> bool:
        with self._connect() as db:
            return db.execute(
                "SELECT 1 FROM allowlist WHERE chat_id=? AND user_id=?",
                (chat_id, user_id),
            ).fetchone() is not None
