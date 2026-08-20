"""拼音转换与查询归一化。

用于拼音搜索：导入时给标题/作者生成拼音（含首字母），
查询端把用户输入归一化成连续小写拼音后匹配。
"""

from __future__ import annotations

import re
import unicodedata

from pypinyin import Style, lazy_pinyin

_TONE_MARK_RE = re.compile(r"[̀-ͯ]")  # NFD 后产生的组合声调符号


def to_pinyin(text: str) -> str:
    """汉字 → 空格分隔的无声调拼音，如 "李白" → "li bai"。"""
    return " ".join(lazy_pinyin(text, style=Style.NORMAL))


def to_initials(text: str) -> str:
    """汉字 → 各音节首字母（连续），如 "李白" → "lb"。"""
    return "".join(syl[0] for syl in lazy_pinyin(text, style=Style.NORMAL) if syl)


def strip_tones(text: str) -> str:
    """去掉声调符号（lǐ bái → li bai）与数字声调（li3 → li）。"""
    nfd = unicodedata.normalize("NFD", text)
    nfd = _TONE_MARK_RE.sub("", nfd)
    nfd = unicodedata.normalize("NFC", nfd)
    return re.sub(r"[0-9]", "", nfd)


def normalize_pinyin_query(query: str) -> str:
    """用户拼音输入 → 连续小写无调拼音："Lǐ Bái" → "libai"。"""
    q = strip_tones(query).lower()
    return re.sub(r"\s+", "", q)


def is_pinyin_query(query: str) -> bool:
    """判断用户输入是否为拼音（只含字母/空格/声调符号/数字，无汉字）。"""
    q = strip_tones(query)
    if not q.strip():
        return False
    return bool(re.fullmatch(r"[a-zA-Z\s]+", q))
