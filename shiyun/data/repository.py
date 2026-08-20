"""语料库查询接口：列表、详情、随机、分页、分组。"""

from __future__ import annotations

import json
import sqlite3
from typing import Iterable

from shiyun.core.models import Poem

_LIMIT = 50


def poem_from_row(row: sqlite3.Row) -> Poem:
    return Poem(
        id=row["id"],
        collection=row["collection"],
        title=row["title"],
        author=row["author"],
        dynasty=row["dynasty"],
        rhythmic=row["rhythmic"],
        chapter=row["chapter"],
        section=row["section"],
        lines=json.loads(row["lines"]),
        notes=row["notes"],
    )


def _where(filters: dict, args: list) -> str:
    clauses = []
    for key, value in filters.items():
        if value is not None and value != "":
            clauses.append(f"{key} = ?")
            args.append(value)
    return " AND ".join(clauses)


def count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM poems").fetchone()[0]


def collections(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    return conn.execute(
        "SELECT collection, COUNT(*) AS n FROM poems GROUP BY collection ORDER BY n DESC"
    ).fetchall()


def list_poems(
    conn: sqlite3.Connection,
    collection: str | None = None,
    author: str | None = None,
    rhythmic: str | None = None,
    offset: int = 0,
    limit: int = _LIMIT,
) -> list[Poem]:
    args: list = []
    where = _where({"collection": collection, "author": author, "rhythmic": rhythmic}, args)
    sql = "SELECT * FROM poems"
    if where:
        sql += " WHERE " + where
    sql += " ORDER BY rowid LIMIT ? OFFSET ?"
    args += [limit, offset]
    return [poem_from_row(r) for r in conn.execute(sql, args).fetchall()]


def get(conn: sqlite3.Connection, poem_id: str) -> Poem | None:
    row = conn.execute("SELECT * FROM poems WHERE id = ?", (poem_id,)).fetchone()
    return poem_from_row(row) if row else None


def random_poem(conn: sqlite3.Connection) -> Poem | None:
    row = conn.execute("SELECT * FROM poems ORDER BY RANDOM() LIMIT 1").fetchone()
    return poem_from_row(row) if row else None


def by_rowid(conn: sqlite3.Connection, rowid: int) -> Poem | None:
    row = conn.execute("SELECT * FROM poems WHERE rowid = ?", (rowid,)).fetchone()
    return poem_from_row(row) if row else None


def authors(conn: sqlite3.Connection, collection: str | None = None) -> list[tuple[str, int]]:
    args: list = []
    where = _where({"collection": collection}, args)
    sql = (
        "SELECT author, COUNT(*) AS n FROM poems"
        + (f" WHERE {where}" if where else "")
        + " AND author != '' GROUP BY author ORDER BY n DESC LIMIT 200"
        if where
        else "SELECT author, COUNT(*) AS n FROM poems WHERE author != '' "
             "GROUP BY author ORDER BY n DESC LIMIT 200"
    )
    return conn.execute(sql, args).fetchall()


def rhythmic_list(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    return conn.execute(
        "SELECT rhythmic, COUNT(*) AS n FROM poems WHERE rhythmic != '' "
        "GROUP BY rhythmic ORDER BY n DESC LIMIT 200"
    ).fetchall()
