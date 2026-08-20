"""每日一诗屏：今天固定的一首诗，可随机切换、进详情操作。"""

from __future__ import annotations

from datetime import date

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer

from shiyun.core.daily import daily_poem
from shiyun.core.models import Poem
from shiyun.data import repository

from ..widgets.poem_view import PoemView
from .detail import DetailScreen


class DailyScreen(Screen):
    BINDINGS = [
        ("enter", "open_detail", "详情"),
        ("n", "next_random", "随机"),
        ("j", "open_detail", "详情"),
    ]

    def __init__(self):
        super().__init__()
        self._view = PoemView()

    def compose(self) -> ComposeResult:
        yield VerticalScroll(self._view, id="daily-scroll")
        yield Footer()

    def on_mount(self) -> None:
        self._show(daily_poem(self.app.conn, date.today()))

    def _show(self, poem: Poem | None) -> None:
        self._view.show_poem(poem)
        if poem:
            self.sub_title = f"{date.today().isoformat()} · 每日一诗 · 回车看详情，n 随机"

    def action_next_random(self) -> None:
        self._show(repository.random_poem(self.app.conn))

    def action_open_detail(self) -> None:
        if self._view.poem:
            self.app.push_screen(DetailScreen(self._view.poem))
