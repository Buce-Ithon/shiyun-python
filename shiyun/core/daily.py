"""每日一诗：按日期哈希确定性选一首。

导入顺序确定 → rowid 稳定，因此同一日期永远得到同一首诗，
可复现、可分享（告诉别人日期即可）。
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import date

from shiyun.core.models import Poem
from shiyun.data import repository


def _seed(date_str: str) -> int:
    h = hashlib.sha1(f"shiyun:daily:{date_str}".encode("utf-8")).hexdigest()
    return int(h[:8], 16)


def daily_poem(conn: sqlite3.Connection, day: date | None = None) -> Poem | None:
    """返回某一天（默认今天）的"每日一诗"。"""
    day = day or date.today()
    total = repository.count(conn)
    if total == 0:
        return None
    offset = _seed(day.isoformat()) % total
    return repository.by_rowid(conn, offset + 1)
