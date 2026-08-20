"""核心逻辑测试：SM-2、每日一诗、搜索、状态存储。"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

import pytest

from shiyun.core.daily import daily_poem
from shiyun.core.models import Poem
from shiyun.core.spaced_repetition import review, sm2
from shiyun.data import db, repository
from shiyun.data.search import search, search_text_for, space_chars, to_query
from shiyun.state.store import StateStore


# ---------- SM-2 ----------

def test_sm2_first_pass():
    interval, ease, reps = sm2(5, 0, 2.5, 0)
    assert interval == 1
    assert reps == 1
    assert ease > 2.5


def test_sm2_second_pass_interval():
    interval, ease, reps = sm2(4, 1, 2.6, 1)
    assert interval == 6
    assert reps == 2


def test_sm2_fail_resets():
    interval, ease, reps = sm2(0, 6, 2.5, 2)
    assert reps == 0
    assert interval == 1


def test_sm2_grade_out_of_range():
    with pytest.raises(ValueError):
        sm2(6, 0, 2.5, 0)


def test_review_due_at_in_future():
    now = datetime(2026, 8, 20, 9, 0)
    r = review(5, 0, 2.5, 0, now=now)
    assert r.due_at > now
    assert r.interval_days >= 1


# ---------- 每日一诗 ----------

@pytest.fixture()
def small_db(tmp_path):
    """造一个小型语料库。"""
    conn = db.connect(tmp_path / "poems.db")
    db.init_schema(conn)
    for i in range(10):
        poem = Poem(
            id=f"id{i}",
            collection="测试",
            title=f"诗{i}",
            author=f"作者{i}",
            dynasty="唐",
            lines=[f"第一句{i}", f"第二句{i}"],
        )
        conn.execute(
            "INSERT INTO poems (rowid, id, collection, title, author, dynasty, rhythmic, chapter, section, lines, text, notes) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (i + 1, poem.id, poem.collection, poem.title, poem.author, poem.dynasty,
             poem.rhythmic, poem.chapter, poem.section,
             '["a","b"]', poem.text, poem.notes),
        )
    conn.commit()
    return conn


def test_daily_deterministic(small_db):
    d = date(2026, 8, 20)
    a = daily_poem(small_db, d)
    b = daily_poem(small_db, d)
    assert a is not None and a.id == b.id


def test_daily_differs_across_days(small_db):
    ids = {daily_poem(small_db, date(2026, 8, d)).id for d in range(20, 28)}
    assert len(ids) > 1  # 不同日期至少覆盖多首


# ---------- 搜索 ----------

def test_search_text_spacing():
    assert space_chars("明月光") == "明 月 光"


def test_search_text_for():
    st = search_text_for("靜夜思", "李白", "床前看月光")
    assert "靜 夜 思" in st
    assert "李 白" in st
    assert "床 前 看 月 光" in st


def test_to_query():
    assert to_query(" 明月 ") == '"明 月"'


def test_search_substring(small_db):
    poem = Poem(
        id="target", collection="测试", title="明月篇", author="某人",
        lines=["床前明月光", "疑是地上霜"],
    )
    small_db.execute(
        "INSERT INTO poems (rowid, id, collection, title, author, dynasty, rhythmic, chapter, section, lines, text, notes) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (99, poem.id, poem.collection, poem.title, poem.author, "", "", "", "",
         '["床前明月光","疑是地上霜"]', poem.text, ""),
    )
    st = search_text_for("明月篇", "某人", poem.text)
    small_db.execute("INSERT INTO poems_fts (rowid, search_text) VALUES (?,?)", (99, st))
    small_db.commit()

    hits = search(small_db, "明月")
    assert any(p.id == "target" for p in hits)


# ---------- 状态存储 ----------

@pytest.fixture()
def store(tmp_path):
    s = StateStore(tmp_path / "state.db")
    yield s
    s.close()


def test_favorite_toggle(store):
    assert not store.is_favorite("p1")
    assert store.toggle_favorite("p1") is True
    assert store.is_favorite("p1")
    assert store.toggle_favorite("p1") is False
    assert not store.is_favorite("p1")


def test_note_roundtrip(store):
    store.set_note("p1", "喜欢的诗")
    assert store.get_note("p1") == "喜欢的诗"
    store.set_note("p1", "  ")
    assert store.get_note("p1") == ""


def test_review_flow(store):
    store.add_to_review("p1")
    assert store.is_learning("p1")
    # 初始 due=now，立即到期
    assert "p1" in store.due_reviews()

    result = store.grade("p1", 5)
    assert result.reps == 1
    # 高分后不再到期
    assert "p1" not in store.due_reviews()
    assert store.learned_count() == 1

    # 把到期时间改到过去，验证再次到期
    past = (datetime.now() - timedelta(days=1)).isoformat(timespec="seconds")
    store.conn.execute("UPDATE reviews SET due_at=? WHERE poem_id='p1'", (past,))
    store.conn.commit()
    assert "p1" in store.due_reviews()
