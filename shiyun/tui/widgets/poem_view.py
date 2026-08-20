"""诗歌正文渲染组件（跨屏复用）。

用 Rich 的 Text 渲染，自动处理全角字符宽度对齐；诗句居中显示，
词牌、注解等元信息置于适当位置。
"""

from __future__ import annotations

from rich.text import Text
from textual.widgets import Static

from shiyun.core.models import Poem

_CONTENT_WIDTH = 40  # 诗句居中对齐的参考宽度


def render_poem(poem: Poem | None) -> Text:
    """把一首诗渲染成 Rich Text。"""
    t = Text()
    if poem is None:
        t.append("（无内容）", style="dim italic")
        return t

    # 标题
    title_style = "bold #e0c068"
    if poem.rhythmic:
        t.append(f"【{poem.rhythmic}】", style="#8a9bb8")
        t.append("  ")
    t.append(f"《{poem.title}》", style=title_style)
    t.append("\n")

    # 作者 · 朝代
    byline = " · ".join(x for x in (poem.author, poem.dynasty) if x)
    if byline:
        t.append(byline, style="italic #7fb08a")
        t.append("\n")

    t.append("\n")

    # 正文（逐行居中）
    for line in poem.lines:
        ln = Text(line)
        ln.align("center", _CONTENT_WIDTH)
        t.append_text(ln)
        t.append("\n")

    # 注释
    if poem.notes:
        t.append("\n")
        t.append("— 注释 —", style="bold #8a9bb8")
        t.append("\n")
        t.append(poem.notes, style="dim")
        t.append("\n")

    return t


def render_blank_lines(poem: Poem, revealed: int) -> Text:
    """背诵模式：已揭示的行正常显示，未揭示的行用全角空格占位。"""
    t = Text()
    t.append(f"《{poem.title}》", style="bold #e0c068")
    if poem.author:
        t.append(f"  {poem.author}", style="italic #7fb08a")
    t.append("\n\n")
    for i, line in enumerate(poem.lines):
        if i < revealed:
            ln = Text(line)
            ln.align("center", _CONTENT_WIDTH)
            t.append_text(ln)
        else:
            ln = Text("　" * len(line))  # 全角空格占位，保持对齐
            ln.align("center", _CONTENT_WIDTH)
            t.append_text(ln)
        t.append("\n")
    return t


class PoemView(Static):
    """展示一首诗的可滚动 Static。"""

    def __init__(self, poem: Poem | None = None, blank_revealed: int | None = None):
        super().__init__("")
        self.poem = poem
        self.blank_revealed = blank_revealed

    def show_poem(self, poem: Poem | None) -> None:
        self.poem = poem
        self.blank_revealed = None
        self.update(render_poem(poem))

    def show_blank(self, poem: Poem, revealed: int) -> None:
        self.poem = poem
        self.blank_revealed = revealed
        self.update(render_blank_lines(poem, revealed))

    def render(self) -> Text:
        if self.poem is None:
            return render_poem(None)
        if self.blank_revealed is not None:
            return render_blank_lines(self.poem, self.blank_revealed)
        return render_poem(self.poem)
