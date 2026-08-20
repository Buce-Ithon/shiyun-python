"""学习状态存储：收藏、笔记、复习记录。

存于独立的 state.db（默认 .shiyun/state.db），与只读语料库分离。
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from shiyun import config
from shiyun.core.spaced_repetition import ReviewResult, review as sm2_review

STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS favorites (
    poem_id    TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    poem_id    TEXT PRIMARY KEY,
    body       TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    poem_id       TEXT PRIMARY KEY,
    due_at        TEXT NOT NULL,
    interval_days REAL NOT NULL,
    ease          REAL NOT NULL,
    reps          INT NOT NULL,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class StateStore:
    def __init__(self, db_path: Path | None = None):
        self.conn = sqlite3.connect(str(db_path or config.STATE_DB))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(STATE_SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # ---------- 收藏 ----------

    def is_favorite(self, poem_id: str) -> bool:
        return self.conn.execute(
            "SELECT 1 FROM favorites WHERE poem_id=?", (poem_id,)
        ).fetchone() is not None

    def toggle_favorite(self, poem_id: str) -> bool:
        """切换收藏状态，返回切换后是否已收藏。"""
        if self.is_favorite(poem_id):
            self.conn.execute("DELETE FROM favorites WHERE poem_id=?", (poem_id,))
            self.conn.commit()
            return False
        self.conn.execute(
            "INSERT OR REPLACE INTO favorites (poem_id, created_at) VALUES (?,?)",
            (poem_id, _now()),
        )
        self.conn.commit()
        return True

    def list_favorites(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT poem_id FROM favorites ORDER BY created_at DESC"
        ).fetchall()
        return [r["poem_id"] for r in rows]

    # ---------- 笔记 ----------

    def get_note(self, poem_id: str) -> str:
        row = self.conn.execute("SELECT body FROM notes WHERE poem_id=?", (poem_id,)).fetchone()
        return row["body"] if row else ""

    def set_note(self, poem_id: str, body: str) -> None:
        if body.strip():
            self.conn.execute(
                "INSERT OR REPLACE INTO notes (poem_id, body, updated_at) VALUES (?,?,?)",
                (poem_id, body, _now()),
            )
        else:
            self.conn.execute("DELETE FROM notes WHERE poem_id=?", (poem_id,))
        self.conn.commit()

    def list_notes(self) -> list[tuple[str, str]]:
        rows = self.conn.execute(
            "SELECT poem_id, body FROM notes ORDER BY updated_at DESC"
        ).fetchall()
        return [(r["poem_id"], r["body"]) for r in rows]

    # ---------- 复习 ----------

    def is_learning(self, poem_id: str) -> bool:
        return self.conn.execute(
            "SELECT 1 FROM reviews WHERE poem_id=?", (poem_id,)
        ).fetchone() is not None

    def add_to_review(self, poem_id: str) -> None:
        """把一首诗加入背诵计划（初始状态：立即到期）。"""
        self.conn.execute(
            "INSERT OR IGNORE INTO reviews (poem_id, due_at, interval_days, ease, reps, created_at) "
            "VALUES (?,?,?,?,?,?)",
            (poem_id, _now(), 0.0, 2.5, 0, _now()),
        )
        self.conn.commit()

    def get_review(self, poem_id: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM reviews WHERE poem_id=?", (poem_id,)).fetchone()
        return dict(row) if row else None

    def due_reviews(self, now: datetime | None = None) -> list[str]:
        """已到期待复习的诗 id，按到期时间排序。"""
        now = now or datetime.now()
        rows = self.conn.execute(
            "SELECT poem_id FROM reviews WHERE due_at <= ? ORDER BY due_at",
            (now.isoformat(timespec="seconds"),),
        ).fetchall()
        return [r["poem_id"] for r in rows]

    def pending_count(self, now: datetime | None = None) -> int:
        return len(self.due_reviews(now))

    def grade(self, poem_id: str, grade: int) -> ReviewResult:
        """按评分更新复习状态，返回新的排期信息。"""
        cur = self.get_review(poem_id)
        if cur is None:
            self.add_to_review(poem_id)
            cur = self.get_review(poem_id)
        result = sm2_review(
            grade,
            cur["interval_days"],
            cur["ease"],
            cur["reps"],
        )
        self.conn.execute(
            "UPDATE reviews SET due_at=?, interval_days=?, ease=?, reps=? WHERE poem_id=?",
            (
                result.due_at.isoformat(timespec="seconds"),
                result.interval_days,
                result.ease,
                result.reps,
                poem_id,
            ),
        )
        self.conn.commit()
        return result

    def learned_count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
