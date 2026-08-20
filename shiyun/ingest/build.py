"""一次性导入器：把 chinese-poetry JSON 归一化进 SQLite。

可重复运行（幂等）：每次先删表再重建。导入顺序确定，
因此 rowid 稳定 —— 这是"每日一诗"确定性实现的基础。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterator

from shiyun import config
from shiyun.core.models import Poem, make_poem_id
from shiyun.core.pinyin import to_pinyin
from shiyun.data import db
from shiyun.data.search import search_text_for
from shiyun.ingest import adapters


def iter_poems(collection: str, corpus: Path) -> Iterator[Poem]:
    """归一化并生成 Poem 对象（含稳定 id）。"""
    dynasty_default = adapters.DEFAULT_DYNASTY.get(collection, "")
    for raw in adapters.iter_poems(collection, corpus):
        lines = raw["lines"]
        if not lines:
            continue
        title = raw["title"] or "无题"
        author = raw["author"]
        poem = Poem(
            id=make_poem_id(collection, title, author, lines[0]),
            collection=collection,
            title=title,
            author=author,
            dynasty=raw["dynasty"] or dynasty_default,
            rhythmic=raw["rhythmic"],
            chapter=raw["chapter"],
            section=raw["section"],
            lines=lines,
            notes=raw["notes"],
        )
        yield poem


def build(
    corpus: Path,
    db_path: Path | None = None,
    include_yuding: bool = False,
    limit_per_collection: int | None = None,
    collections: list[str] | None = None,
) -> dict[str, int]:
    """重建语料库，返回各数据集导入数量统计。"""
    db_path = db_path or config.POEMS_DB
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = db.connect(db_path)
    db.drop_schema(conn)
    db.init_schema(conn)

    if collections is None:
        collections = adapters.available_collections(corpus)
        if not include_yuding:
            collections = [c for c in collections if c != "御定全唐詩"]

    stats: dict[str, int] = {}
    seen: set[tuple[str, str, str, str]] = set()
    rowid = 0
    for collection in collections:
        if collection == "御定全唐詩" and not include_yuding:
            continue
        poem_rows: list[tuple] = []
        fts_rows: list[tuple] = []
        count = 0
        for poem in iter_poems(collection, corpus):
            key = (poem.collection, poem.title, poem.author, poem.lines[0] if poem.lines else "")
            if key in seen:
                continue
            seen.add(key)
            if limit_per_collection is not None and count >= limit_per_collection:
                break
            rowid += 1
            # 拼音算一次，首字母由拼音推导（避免重复调用 pypinyin）
            pinyin_display = (to_pinyin(poem.title) + " " + to_pinyin(poem.author)).strip()
            initials = "".join(syl[0] for syl in pinyin_display.split() if syl)
            py_search = " ".join(pinyin_display.replace(" ", ""))      # 连续拼音逐字符空格
            py_initials = " ".join(initials)
            poem_rows.append(
                (
                    rowid, poem.id, poem.collection, poem.title, poem.author,
                    poem.dynasty, poem.rhythmic, poem.chapter, poem.section,
                    json.dumps(poem.lines, ensure_ascii=False), poem.text, poem.notes,
                    pinyin_display, py_search, py_initials,
                )
            )
            fts_rows.append((
                rowid,
                search_text_for(poem.title, poem.author, poem.text),
                py_search,
                py_initials,
            ))
            count += 1
        _insert(conn, poem_rows, fts_rows)
        stats[collection] = count
    conn.close()
    return stats


def _insert(
    conn: sqlite3.Connection,
    poem_rows: list[tuple],
    fts_rows: list[tuple],
) -> None:
    conn.executemany(
        """
        INSERT INTO poems
            (rowid, id, collection, title, author, dynasty, rhythmic,
             chapter, section, lines, text, notes, pinyin, py_search, py_initials)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        poem_rows,
    )
    conn.executemany(
        "INSERT INTO poems_fts (rowid, search_text, search_pinyin, search_initials) VALUES (?,?,?,?)",
        fts_rows,
    )
    conn.commit()


if __name__ == "__main__":
    import sys

    stats = build(Path(sys.argv[1]) if len(sys.argv) > 1 else config.corpus_dir())
    for k, v in stats.items():
        print(f"{k}: {v}")
    print("总计:", sum(stats.values()))
