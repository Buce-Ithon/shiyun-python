"""中文全文搜索（FTS5）。

FTS5 的 unicode61 分词器把连续汉字当成一个 token，子串搜不到。
解决：导入时把 标题/作者/正文 逐字符插空格（"床 前 明 月 光"），
查询端同样逐字符插空格后做 phrase MATCH —— 任意长度的子串都能命中，
对"明月""春风"这类 2 字关键词尤其关键。
"""

from __future__ import annotations

import sqlite3

from shiyun.core.models import Poem
from shiyun.core.pinyin import is_pinyin_query, normalize_pinyin_query


def space_chars(s: str) -> str:
    """把字符串逐字符用空格隔开，供 FTS5 分词。"""
    return " ".join(s)


def search_text_for(title: str, author: str, text: str) -> str:
    """生成写入 poems_fts 的 search_text。"""
    parts = []
    for field in (title, author, text):
        if field:
            parts.append(space_chars(field))
    return "\n".join(parts)


def to_query(user_input: str) -> str:
    """把用户输入转成 FTS5 phrase 查询。"""
    q = "".join(user_input.split())  # 去掉空格
    q = q.replace('"', "")           # 去掉引号，避免注入短语语法
    if not q:
        return ""
    return '"' + space_chars(q) + '"'


def search(
    conn: sqlite3.Connection,
    query: str,
    limit: int = 50,
    offset: int = 0,
) -> list[Poem]:
    """按全文搜索（支持分页）。拼音查询自动识别并走拼音路径；其余走中文 FTS。"""
    if is_pinyin_query(query):
        return search_pinyin(conn, query, limit, offset)

    fts_query = to_query(query)
    if fts_query:
        try:
            rows = conn.execute(
                """
                SELECT p.* FROM poems p
                JOIN poems_fts f ON f.rowid = p.rowid
                WHERE poems_fts MATCH ?
                ORDER BY rank
                LIMIT ? OFFSET ?
                """,
                (fts_query, limit, offset),
            ).fetchall()
            if rows:
                return [_poem_from_row(r) for r in rows]
        except sqlite3.OperationalError:
            pass  # MATCH 语法问题等，回退 LIKE

    # 回退：普通子串匹配（标题优先，再正文）
    like = f"%{query}%"
    rows = conn.execute(
        """
        SELECT * FROM poems
        WHERE title LIKE ? OR author LIKE ? OR text LIKE ?
        LIMIT ? OFFSET ?
        """,
        (like, like, like, limit, offset),
    ).fetchall()
    return [_poem_from_row(r) for r in rows]


def search_pinyin(
    conn: sqlite3.Connection,
    query: str,
    limit: int = 50,
    offset: int = 0,
) -> list[Poem]:
    """拼音搜索：匹配标题/作者的拼音全文与首字母（支持分页）。

    用户输入 "libai" / "Lǐ Bái" / "lb" / "jingyesi" 均能命中。
    匹配串用与中文搜索相同的"逐字符插空格"技巧做 FTS 短语匹配。
    """
    q = normalize_pinyin_query(query)
    if not q:
        return []
    phrase = '"' + " ".join(q) + '"'
    match_query = f"search_pinyin : {phrase} OR search_initials : {phrase}"
    try:
        rows = conn.execute(
            """
            SELECT p.* FROM poems p
            JOIN poems_fts f ON f.rowid = p.rowid
            WHERE poems_fts MATCH ?
            ORDER BY rank
            LIMIT ? OFFSET ?
            """,
            (match_query, limit, offset),
        ).fetchall()
        return [_poem_from_row(r) for r in rows]
    except sqlite3.OperationalError:
        return []


def _count_fts(conn: sqlite3.Connection, fts_query: str) -> int:
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM poems_fts WHERE poems_fts MATCH ?",
            (fts_query,),
        ).fetchone()[0]
    except sqlite3.OperationalError:
        return 0


def search_count(conn: sqlite3.Connection, query: str) -> int:
    """返回某查询的总命中数（与 search 同路径，用于分页）。"""
    if is_pinyin_query(query):
        q = normalize_pinyin_query(query)
        if not q:
            return 0
        phrase = '"' + " ".join(q) + '"'
        match_query = f"search_pinyin : {phrase} OR search_initials : {phrase}"
        return _count_fts(conn, match_query)

    fts_query = to_query(query)
    if fts_query:
        n = _count_fts(conn, fts_query)
        if n:
            return n
    like = f"%{query}%"
    return conn.execute(
        "SELECT COUNT(*) FROM poems WHERE title LIKE ? OR author LIKE ? OR text LIKE ?",
        (like, like, like),
    ).fetchone()[0]


def _poem_from_row(row: sqlite3.Row) -> Poem:
    import json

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
