"""统一诗歌数据模型。

所有数据集的 JSON 形态各异（字段名、顶层结构不同），导入器把
它们归一化为本模块的 Poem。展示、搜索、背诵都只依赖这个模型。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


def make_poem_id(collection: str, title: str, author: str, first_line: str) -> str:
    """稳定 id：同一首诗在重建数据库后 id 不变。"""
    key = f"{collection}|{title}|{author}|{first_line}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


@dataclass
class Poem:
    id: str
    collection: str
    title: str
    author: str = ""
    dynasty: str = ""
    rhythmic: str = ""          # 词牌名（宋词、五代、纳兰等）
    chapter: str = ""           # 诗经篇名 / 论语篇名
    section: str = ""           # 次要分组（诗经节）
    lines: list[str] = field(default_factory=list)
    notes: str = ""             # 注解 / prologue / 评论

    @property
    def text(self) -> str:
        """全文（行间换行），供搜索与展示。"""
        return "\n".join(self.lines)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "collection": self.collection,
            "title": self.title,
            "author": self.author,
            "dynasty": self.dynasty,
            "rhythmic": self.rhythmic,
            "chapter": self.chapter,
            "section": self.section,
            "lines": self.lines,
            "notes": self.notes,
        }
