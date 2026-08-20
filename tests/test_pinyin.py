"""拼音搜索测试：归一化、查询识别、FTS 匹配。"""

from __future__ import annotations

import pytest

from shiyun.core.pinyin import (
    is_pinyin_query,
    normalize_pinyin_query,
    strip_tones,
    to_initials,
    to_pinyin,
)


# ---------- 转换 ----------

def test_to_pinyin():
    assert to_pinyin("李白") == "li bai"
    assert to_pinyin("明月") == "ming yue"
    assert to_pinyin("靜夜思") == "jing ye si"  # 繁体


def test_to_initials():
    assert to_initials("李白") == "lb"
    assert to_initials("明月") == "my"
    assert to_initials("靜夜思") == "jys"


def test_strip_tones():
    assert strip_tones("lǐ bái") == "li bai"
    assert strip_tones("li3bai4") == "libai"


def test_normalize_pinyin_query():
    assert normalize_pinyin_query("Lǐ Bái") == "libai"
    assert normalize_pinyin_query(" li bai ") == "libai"
    assert normalize_pinyin_query("jingyesi") == "jingyesi"


# ---------- 查询识别 ----------

def test_is_pinyin_query():
    assert is_pinyin_query("libai")
    assert is_pinyin_query("li bai")
    assert is_pinyin_query("Lǐ Bái")
    assert is_pinyin_query("lb")
    assert not is_pinyin_query("李白")
    assert not is_pinyin_query("明月")
    assert not is_pinyin_query("")
    assert not is_pinyin_query("床前看月光")


# ---------- 搜索集成 ----------

from shiyun.data import db
from shiyun.data.search import search, search_pinyin, space_chars
from shiyun.core.models import Poem


@pytest.fixture()
def py_db(tmp_path):
    conn = db.connect(tmp_path / "poems.db")
    db.init_schema(conn)
    rows = [
        ("李白", "靜夜思", "床前看月光"),
        ("王维", "竹里馆", "深林人不知，明月来相照"),
        ("蘇軾", "念奴嬌·赤壁懷古", "大江東去"),
        ("佚名", "無題", "落花人獨立"),
    ]
    for i, (author, title, first_line) in enumerate(rows, start=1):
        from shiyun.core.pinyin import to_pinyin, to_initials
        pid = f"p{i}"
        pinyin_display = (to_pinyin(title) + " " + to_pinyin(author)).strip()
        py_search = " ".join(pinyin_display.replace(" ", ""))
        py_initials = " ".join(to_initials(title) + to_initials(author))
        text = first_line
        conn.execute(
            "INSERT INTO poems (rowid, id, collection, title, author, dynasty, rhythmic, chapter, section, lines, text, notes, pinyin, py_search, py_initials) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (i, pid, "测试", title, author, "唐", "", "", "", f'["{first_line}"]', text, "",
             pinyin_display, py_search, py_initials),
        )
        st = space_chars(title + author + text)
        conn.execute(
            "INSERT INTO poems_fts (rowid, search_text, search_pinyin, search_initials) VALUES (?,?,?,?)",
            (i, st, py_search, py_initials),
        )
    conn.commit()
    return conn


def test_search_pinyin_full(py_db):
    hits = search(py_db, "libai")
    assert any(p.author == "李白" for p in hits)


def test_search_pinyin_tone_input(py_db):
    hits = search(py_db, "Lǐ Bái")
    assert any(p.author == "李白" for p in hits)


def test_search_pinyin_initials(py_db):
    hits = search(py_db, "lb")
    assert any(p.author == "李白" for p in hits)
    # 标题首字母
    hits = search(py_db, "jys")
    assert any(p.title == "靜夜思" for p in hits)


def test_search_pinyin_title(py_db):
    hits = search(py_db, "jingyesi")
    assert any(p.title == "靜夜思" for p in hits)


def test_search_pinyin_partial(py_db):
    hits = search(py_db, "jingye")
    assert any(p.title == "靜夜思" for p in hits)


def test_chinese_search_still_works(py_db):
    hits = search(py_db, "明月")
    assert any(p.title == "竹里馆" for p in hits)
    # 中文查询不会被当成拼音
    assert not is_pinyin_query("明月")
