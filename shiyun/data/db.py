"""SQLite 连接与语料库 schema。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE poems (
    id         TEXT PRIMARY KEY,
    collection TEXT NOT NULL,
    title      TEXT NOT NULL,
    author     TEXT DEFAULT '',
    dynasty    TEXT DEFAULT '',
    rhythmic   TEXT DEFAULT '',
    chapter    TEXT DEFAULT '',
    section    TEXT DEFAULT '',
    lines      TEXT NOT NULL,          -- JSON array
    text       TEXT NOT NULL,
    notes      TEXT DEFAULT '',
    pinyin     TEXT DEFAULT '',        -- 展示用拼音 "li bai"
    py_search  TEXT DEFAULT '',        -- FTS：连续拼音逐字符空格 "l i b a i"
    py_initials TEXT DEFAULT ''        -- FTS：首字母逐字符空格 "l b"
);
CREATE INDEX idx_poems_collection ON poems(collection);
CREATE INDEX idx_poems_author     ON poems(author);
CREATE INDEX idx_poems_title      ON poems(title);
CREATE INDEX idx_poems_rhythmic   ON poems(rhythmic);
CREATE VIRTUAL TABLE poems_fts USING fts5(search_text, search_pinyin, search_initials);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def drop_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        "DROP TABLE IF EXISTS poems_fts;"
        "DROP TABLE IF EXISTS poems;"
    )
    conn.commit()


def table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None
