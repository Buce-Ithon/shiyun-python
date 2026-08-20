"""诗云主应用：导航与快捷键调度。"""

from __future__ import annotations

import sqlite3

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Footer, Header

from shiyun.state.store import StateStore

from .screens.browse import BrowseScreen
from .screens.daily import DailyScreen
from .screens.favorites import FavoritesScreen
from .screens.review import ReviewScreen
from .screens.search import SearchScreen

CSS = """
Screen {
    background: $surface;
}

#coll-tree {
    width: 36;
    border-right: solid $primary-darken-2;
}

#poem-table, #result-table, #fav-table {
    width: 1fr;
}

#search-input {
    dock: top;
    margin: 1 2;
    border: round $primary;
}

DataTable {
    height: 1fr;
}

VerticalScroll {
    height: 1fr;
    padding: 1 3;
}

Header {
    background: $primary-darken-2;
}
"""


class PoetryApp(App):
    """终端里的中文诗歌学习工具。"""

    TITLE = "诗云"
    SUB_TITLE = "中文诗歌学习 · chinese-poetry"
    CSS = CSS
    BINDINGS = [
        Binding("b", "go_browse", "浏览"),
        Binding("/", "go_search", "搜索"),
        Binding("d", "go_daily", "每日"),
        Binding("f", "go_favorites", "收藏"),
        Binding("r", "go_review", "复习"),
        Binding("q", "back_or_quit", "返回/退出"),
        Binding("ctrl+c", "quit", "退出", priority=True),
    ]

    def __init__(self, conn: sqlite3.Connection, store: StateStore):
        super().__init__()
        self.conn = conn
        self.store = store

    def compose(self) -> ComposeResult:
        yield Header()
        yield Footer()

    def on_mount(self) -> None:
        self.push_screen(BrowseScreen())

    # ---- 导航 ----

    def _nav_to(self, screen: Screen) -> None:
        # 先回到根（浏览屏），再推入目标屏，避免无限堆栈
        while len(self.screen_stack) > 1:
            self.pop_screen()
        self.push_screen(screen)

    def action_go_browse(self) -> None:
        self._nav_to(BrowseScreen())

    def action_go_search(self) -> None:
        self._nav_to(SearchScreen())

    def action_go_daily(self) -> None:
        self._nav_to(DailyScreen())

    def action_go_favorites(self) -> None:
        self._nav_to(FavoritesScreen())

    def action_go_review(self) -> None:
        self._nav_to(ReviewScreen())

    def action_back_or_quit(self) -> None:
        if len(self.screen_stack) > 1:
            self.pop_screen()
        else:
            self.exit()
