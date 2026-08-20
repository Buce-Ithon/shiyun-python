"""各数据集 → 归一化记录的适配器。

chinese-poetry 语料每个数据集的 JSON 形态都不同：
- 顶层可能是 list 或 dict
- 正文字段名不同（paragraphs / content / para）
- 有无 author、有无词牌 rhythmic、有无注释
- 蒙学、四书五经 等 dict 形态且各文件结构不一

本模块为每个数据集写一个适配器，统一 yield 出规范化字典：
    {title, author, dynasty, rhythmic, chapter, section, lines(list[str]), notes}
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable, Iterator

# 各数据集默认朝代（元曲自带 dynasty 字段会覆盖）
DEFAULT_DYNASTY: dict[str, str] = {
    "全唐诗": "唐",
    "宋词": "宋",
    "御定全唐詩": "唐",
    "诗经": "先秦",
    "楚辞": "战国",
    "论语": "春秋",
    "四书五经": "先秦",
    "蒙学": "",
    "元曲": "元",
    "幽梦影": "清",
    "水墨唐诗": "唐",
    "纳兰性德": "清",
    "曹操诗集": "汉末",
    "五代诗词": "五代",
}

# 蒙学、四书五经 等数据集里会出现哪些正文键
_PARAGRAPH_KEYS = ("paragraphs", "content", "para")


def _load(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _as_list(data) -> list:
    return data if isinstance(data, list) else []


def _norm_title(raw) -> str:
    t = (raw.get("title") or "").strip()
    return t


# ---------- 适配器主体 ----------

def _adhoc_list_adapter(
    paths,
    *,
    lines_key="paragraphs",
    rhythmic_key=None,
    notes_key=None,
    chapter_key=None,
    section_key=None,
    author_key="author",
    dynasty_key=None,
    default_author="",
) -> Iterator[dict]:
    """通用 list 适配器：每文件是一个对象列表。"""
    for p in paths:
        for item in _as_list(_load(p)):
            lines = item.get(lines_key)
            if not lines:
                continue
            dynasty = ""
            if dynasty_key and item.get(dynasty_key):
                dynasty = _map_dynasty(str(item.get(dynasty_key)))
            yield {
                "title": _norm_title(item),
                "author": (item.get(author_key) or default_author or "").strip(),
                "dynasty": dynasty,
                "rhythmic": (item.get(rhythmic_key) or "").strip() if rhythmic_key else "",
                "chapter": (item.get(chapter_key) or "").strip() if chapter_key else "",
                "section": (item.get(section_key) or "").strip() if section_key else "",
                "lines": lines,
                "notes": _notes(item, notes_key),
            }


def _map_dynasty(value: str) -> str:
    """把语料里的朝代值归一化（如元曲的 'yuan' → '元'）。"""
    m = re.match(r"(唐|宋|元|明|清|先秦|春秋|战国|汉末|五代)", value)
    if m:
        return m.group(1)
    aliases = {"yuan": "元", "tang": "唐", "song": "宋", "ming": "明", "qing": "清"}
    return aliases.get(value.lower(), "")


def _notes(item: dict, notes_key: str | None) -> str:
    if not notes_key:
        return ""
    v = item.get(notes_key)
    if isinstance(v, list):
        return "\n".join(str(x) for x in v)
    return (v or "").strip()


# ---------- 各数据集适配器 ----------

def _adapter_tang(root: Path) -> Iterator[dict]:
    yield from _adhoc_list_adapter(
        sorted((root / "全唐诗").glob("poet.*.json")),
        lines_key="paragraphs",
        author_key="author",
        dynasty_key=None,
    )


def _adapter_songci(root: Path) -> Iterator[dict]:
    yield from _adhoc_list_adapter(
        sorted((root / "宋词").glob("ci.song.*.json")),
        lines_key="paragraphs",
        rhythmic_key="rhythmic",
    )


def _adapter_yuding(root: Path) -> Iterator[dict]:
    """御定全唐詩（OCR 版，与全唐诗重复），默认不导入。"""
    yield from _adhoc_list_adapter(
        sorted((root / "御定全唐詩").glob("*.json")),
        lines_key="paragraphs",
    )


def _adapter_shijing(root: Path) -> Iterator[dict]:
    for p in sorted((root / "诗经").glob("*.json")):
        for item in _as_list(_load(p)):
            lines = item.get("content")
            if not lines:
                continue
            yield {
                "title": _norm_title(item),
                "author": "",
                "dynasty": "",
                "rhythmic": "",
                "chapter": (item.get("chapter") or "").strip(),
                "section": (item.get("section") or "").strip(),
                "lines": lines,
                "notes": "",
            }


def _adapter_chuci(root: Path) -> Iterator[dict]:
    for p in sorted((root / "楚辞").glob("*.json")):
        for item in _as_list(_load(p)):
            lines = item.get("content")
            if not lines:
                continue
            yield {
                "title": _norm_title(item),
                "author": (item.get("author") or "").strip(),
                "dynasty": "",
                "rhythmic": "",
                "chapter": "",
                "section": (item.get("section") or "").strip(),
                "lines": lines,
                "notes": "",
            }


def _adapter_lunyu(root: Path) -> Iterator[dict]:
    for p in sorted((root / "论语").glob("*.json")):
        for item in _as_list(_load(p)):
            lines = item.get("paragraphs")
            if not lines:
                continue
            yield {
                "title": (item.get("chapter") or p.stem or "").strip(),
                "author": "",
                "dynasty": "",
                "rhythmic": "",
                "chapter": (item.get("chapter") or "").strip(),
                "section": "",
                "lines": lines,
                "notes": "",
            }


def _adapter_sishuwujing(root: Path) -> Iterator[dict]:
    """四书五经：每文件是一个 dict，如 {"chapter": "大學", "paragraphs": [...]}。"""
    for p in sorted((root / "四书五经").glob("*.json")):
        data = _load(p)
        if isinstance(data, dict):
            data = [data]
        for item in data:
            lines = item.get("paragraphs") or item.get("content")
            if not lines:
                continue
            yield {
                "title": (item.get("chapter") or p.stem or "").strip(),
                "author": "",
                "dynasty": "",
                "rhythmic": "",
                "chapter": (item.get("chapter") or p.stem or "").strip(),
                "section": "",
                "lines": lines,
                "notes": "",
            }


def _entry_author(entry: dict) -> str:
    """从嵌套条目里取作者，如 "先秦：左丘明" → "左丘明"。"""
    a = (entry.get("author") or "").strip()
    for sep in ("：", ":"):
        if sep in a:
            a = a.split(sep, 1)[1].strip()
            break
    return a


def _find_block(value, depth: int = 0):
    """递归找最内层的"字符串列表"正文，同时带回该层的章节名与作者。

    蒙学各文件形态差异大：
      {paragraphs:[str]} / {content:[{chapter,paragraphs}]}
      {content:[{title,content:[{chapter,source,author,paragraphs}]}]}
      {content:[{type,content:[{chapter,author,paragraphs}]}]}
    返回 (lines, chapter, author) 或 None。
    """
    if depth > 5 or value is None:
        return None
    if isinstance(value, dict):
        chapter = (value.get("chapter") or value.get("title") or "").strip()
        author = _entry_author(value)
        for key in ("paragraphs", "content", "para"):
            v = value.get(key)
            if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                return v, chapter, author
        for key in ("content", "paragraphs", "body"):
            v = value.get(key)
            if isinstance(v, list):
                for item in v:
                    found = _find_block(item, depth + 1)
                    if found:
                        return found
        return None
    return None


def _adapter_mengxue(root: Path) -> Iterator[dict]:
    """蒙学：dict 形态，各文件结构不同，统一递归提取最内层正文块。"""
    for p in sorted((root / "蒙学").glob("*.json")):
        data = _load(p)
        if not isinstance(data, dict):
            continue
        base_title = (data.get("title") or p.stem).strip()
        default_author = (data.get("author") or "").strip()
        entries = data.get("content")
        if not isinstance(entries, list):
            entries = [data]
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            block = _find_block(entry)
            if not block:
                continue
            lines, chapter, author = block
            yield {
                "title": chapter or base_title,
                "author": author or default_author,
                "dynasty": "",
                "rhythmic": "",
                "chapter": chapter,
                "section": "",
                "lines": lines,
                "notes": "",
            }


def _adapter_yuanqu(root: Path) -> Iterator[dict]:
    yield from _adhoc_list_adapter(
        sorted((root / "元曲").glob("*.json")),
        lines_key="paragraphs",
        dynasty_key="dynasty",
    )


def _adapter_youmengying(root: Path) -> Iterator[dict]:
    for p in sorted((root / "幽梦影").glob("*.json")):
        for item in _as_list(_load(p)):
            content = item.get("content")
            if not content:
                continue
            # content 可能是单字符串（按行切）或已是一列表
            lines = [l for l in content.split("\n") if l.strip()] if isinstance(content, str) else content
            if not lines:
                continue
            head = lines[0] if lines else content
            yield {
                "title": head[:14] + "…" if len(head) > 15 else head,
                "author": "张潮",
                "dynasty": "清",
                "rhythmic": "",
                "chapter": "",
                "section": "",
                "lines": lines,
                "notes": _notes(item, "comment"),
            }


def _adapter_shuimo(root: Path) -> Iterator[dict]:
    yield from _adhoc_list_adapter(
        sorted((root / "水墨唐诗").glob("*.json")),
        lines_key="paragraphs",
        notes_key="prologue",
    )


def _adapter_nalan(root: Path) -> Iterator[dict]:
    yield from _adhoc_list_adapter(
        sorted((root / "纳兰性德").glob("*.json")),
        lines_key="para",
    )


def _adapter_caocao(root: Path) -> Iterator[dict]:
    yield from _adhoc_list_adapter(
        sorted((root / "曹操诗集").glob("*.json")),
        lines_key="paragraphs",
        default_author="曹操",
    )


def _adapter_wudai(root: Path) -> Iterator[dict]:
    yield from _adhoc_list_adapter(
        sorted((root / "五代诗词").glob("**/*.json")),
        lines_key="paragraphs",
        rhythmic_key="rhythmic",
        notes_key="notes",
    )


# 适配器注册表
ADAPTERS: dict[str, Callable[[Path], Iterator[dict]]] = {
    "全唐诗": _adapter_tang,
    "宋词": _adapter_songci,
    "御定全唐詩": _adapter_yuding,
    "诗经": _adapter_shijing,
    "楚辞": _adapter_chuci,
    "论语": _adapter_lunyu,
    "四书五经": _adapter_sishuwujing,
    "蒙学": _adapter_mengxue,
    "元曲": _adapter_yuanqu,
    "幽梦影": _adapter_youmengying,
    "水墨唐诗": _adapter_shuimo,
    "纳兰性德": _adapter_nalan,
    "曹操诗集": _adapter_caocao,
    "五代诗词": _adapter_wudai,
}

# 默认导入顺序（御定全唐詩 排最后，默认关闭）
COLLECTIONS = [
    "全唐诗", "宋词", "诗经", "楚辞", "论语", "四书五经",
    "蒙学", "元曲", "幽梦影", "水墨唐诗", "纳兰性德", "曹操诗集", "五代诗词",
    "御定全唐詩",
]


def available_collections(root: Path) -> list[str]:
    """仅返回语料目录里实际存在的数据集。"""
    return [c for c in COLLECTIONS if (root / c).is_dir()]


def iter_poems(collection: str, root: Path) -> Iterator[dict]:
    """按数据集名 yield 归一化记录。"""
    adapter = ADAPTERS[collection]
    yield from adapter(root)
