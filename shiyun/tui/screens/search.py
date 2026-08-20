"""搜索屏：输入即搜（防抖）、结果分页、Tab 切换输入框/结果表。"""

from __future__ import annotations

from functools import partial

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import DataTable, Footer, Input

from shiyun.core.models import Poem
from shiyun.data.search import search, search_count

from .detail import DetailScreen

_DEBOUNCE_S = 0.3
_PAGE = 50


class SearchScreen(Screen):
    BINDINGS = [
        ("tab", "cycle_focus", "切换 输入/结果"),
        ("shift+tab", "cycle_focus", "切换 输入/结果"),
        ("j", "cursor_down", "下移"),
        ("k", "cursor_up", "上移"),
        ("n", "next_page", "下一页"),
        ("p", "prev_page", "上一页"),
        ("escape", "close", "返回"),
        ("ctrl+enter", "search_now", "立即搜索"),
    ]

    def __init__(self):
        super().__init__()
        self._results: list[Poem] = []
        self._query = ""
        self._offset = 0
        self._total = 0
        self._timer = None

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Input(
                placeholder="搜索标题 / 作者 / 诗句 / 拼音…（如 明月、libai、jingyesi、lb）",
                id="search-input",
            )
            yield DataTable(id="result-table")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(Input).focus()
        table = self.query_one(DataTable)
        table.cursor_type = "row"
        table.zebra_stripes = True
        table.add_column("标题", width=28)
        table.add_column("作者", width=14)
        table.add_column("朝代", width=6)
        self.sub_title = "输入关键词开始搜索（Tab 在输入框与结果间切换，n/p 翻页）"

    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self._timer.stop()
            self._timer = None

    def on_input_changed(self, event: Input.Changed) -> None:
        self._cancel_timer()
        query = event.value.strip()
        if not query:
            self._clear()
            return
        self._timer = self.set_timer(_DEBOUNCE_S, partial(self._run, query))

    def _clear(self) -> None:
        self.query_one(DataTable).clear()
        self._results = []
        self._query = ""
        self._offset = 0
        self._total = 0
        self.sub_title = "输入关键词开始搜索"

    def _run(self, query: str) -> None:
        self._query = query
        self._offset = 0
        self._load()

    def _load(self) -> None:
        self._results = search(self.app.conn, self._query, limit=_PAGE, offset=self._offset)
        self._total = search_count(self.app.conn, self._query)
        table = self.query_one(DataTable)
        table.clear()
        for poem in self._results:
            table.add_row(poem.title, poem.author, poem.dynasty, key=poem.id)
        pages = max(1, (self._total + _PAGE - 1) // _PAGE)
        cur_page = self._offset // _PAGE + 1
        self.sub_title = (
            f"「{self._query}」共 {self._total} 条 · 第 {cur_page}/{pages} 页"
            f"（Tab 切结果 · j/k 移动 · n/p 翻页 · Enter 打开）"
        )

    # ---- 焦点切换（输入框 ↔ 结果表）----

    def action_cycle_focus(self) -> None:
        inp = self.query_one(Input)
        table = self.query_one(DataTable)
        if inp.has_focus:
            if self._results:
                table.focus()
        else:
            inp.focus()

    def action_cursor_down(self) -> None:
        self.query_one(DataTable).action_cursor_down()

    def action_cursor_up(self) -> None:
        self.query_one(DataTable).action_cursor_up()

    # ---- 翻页 ----

    def action_next_page(self) -> None:
        if self._query and self._offset + _PAGE < self._total:
            self._offset += _PAGE
            self._load()

    def action_prev_page(self) -> None:
        if self._offset > 0:
            self._offset -= _PAGE
            self._load()

    # ---- 打开详情 ----

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        poem_id = str(event.row_key.value)
        poems = self._results
        index = next((i for i, p in enumerate(poems) if p.id == poem_id), 0)
        if poems:
            self.app.push_screen(DetailScreen(poems[index], context=poems, index=index))

    def on_screen_resume(self) -> None:
        self.query_one(Input).focus()

    def action_close(self) -> None:
        self.dismiss()

    def action_search_now(self) -> None:
        query = self.query_one(Input).value.strip()
        if query:
            self._run(query)
