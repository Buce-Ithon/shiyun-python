"""诗歌详情屏：展示一首诗，支持收藏、笔记、加入背诵、上下文内上/下首。"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Footer, Input, Label

from shiyun.core.models import Poem
from shiyun.data import repository

from ..widgets.poem_view import PoemView


class NoteModal(ModalScreen[str]):
    """笔记编辑弹窗。dismiss(value) 返回笔记文本。"""

    BINDINGS = [("escape", "cancel", "取消"), ("ctrl+enter", "save", "保存")]

    def __init__(self, poem_id: str, body: str = ""):
        super().__init__()
        self.poem_id = poem_id
        self.body = body

    def compose(self) -> ComposeResult:
        yield Label("笔记（Ctrl+Enter 保存，Esc 取消）")
        yield Input(value=self.body, placeholder="写下你的想法…")

    def on_mount(self) -> None:
        self.query_one(Input).focus()

    def action_cancel(self) -> None:
        self.dismiss(None)

    def action_save(self) -> None:
        self.dismiss(self.query_one(Input).value)


class DetailScreen(ModalScreen):
    """诗歌详情。context 为可选的上/下首导航列表。"""

    BINDINGS = [
        ("j", "next", "下一首"),
        ("k", "prev", "上一首"),
        ("f", "toggle_favorite", "收藏"),
        ("n", "edit_note", "笔记"),
        ("r", "add_review", "背诵"),
        ("q", "close", "返回"),
        ("escape", "close", "返回"),
    ]

    def __init__(self, poem: Poem, context: list[Poem] | None = None, index: int = 0):
        super().__init__()
        self._poems = context if context else [poem]
        self._index = min(index, len(self._poems) - 1)
        self.poem = self._poems[self._index]
        self._view = PoemView(self.poem)

    def compose(self) -> ComposeResult:
        yield VerticalScroll(self._view, id="poem-scroll")
        yield Footer()

    def on_mount(self) -> None:
        self._refresh_meta()

    # ---- 导航 ----

    def _step(self, delta: int) -> None:
        if len(self._poems) <= 1:
            # 单首上下文：直接随机换一首
            p = repository.random_poem(self.app.conn)
            if p:
                self.poem = p
                self._view.show_poem(p)
                self._refresh_meta()
            return
        self._index = (self._index + delta) % len(self._poems)
        self.poem = self._poems[self._index]
        self._view.show_poem(self.poem)
        self._refresh_meta()

    def action_next(self) -> None:
        self._step(1)

    def action_prev(self) -> None:
        self._step(-1)

    # ---- 操作 ----

    def _refresh_meta(self) -> None:
        fav = self.app.store.is_favorite(self.poem.id)
        note = bool(self.app.store.get_note(self.poem.id))
        learning = self.app.store.is_learning(self.poem.id)
        marks = []
        if fav:
            marks.append("♥ 已收藏")
        if note:
            marks.append("✎ 有笔记")
        if learning:
            marks.append("◎ 背诵中")
        title = f"《{self.poem.title}》"
        if marks:
            title += "  " + " ".join(marks)
        self.title = title

    def action_toggle_favorite(self) -> None:
        now_fav = self.app.store.toggle_favorite(self.poem.id)
        self._refresh_meta()
        self.app.notify("已加入收藏" if now_fav else "已取消收藏")

    def action_edit_note(self) -> None:
        def _save(result: str | None) -> None:
            if result is not None:
                self.app.store.set_note(self.poem.id, result)
                self._refresh_meta()
                self.app.notify("笔记已保存")

        self.app.push_screen(NoteModal(self.poem.id, self.app.store.get_note(self.poem.id)), _save)

    def action_add_review(self) -> None:
        self.app.store.add_to_review(self.poem.id)
        self.app.notify("已加入背诵计划")

    def action_close(self) -> None:
        self.dismiss()

    def on_modal_dismissed(self, _) -> None:
        pass
