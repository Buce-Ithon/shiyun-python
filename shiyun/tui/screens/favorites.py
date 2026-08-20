"""收藏屏：收藏列表 → 回车进详情（详情里可取消收藏、写笔记）。"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import DataTable, Footer

from shiyun.core.models import Poem
from shiyun.data import repository

from .detail import DetailScreen


class FavoritesScreen(Screen):
    def __init__(self):
        super().__init__()
        self._poems: list[Poem] = []

    def compose(self) -> ComposeResult:
        yield DataTable(id="fav-table")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.cursor_type = "row"
        table.zebra_stripes = True
        table.add_column("标题", width=28)
        table.add_column("作者", width=14)
        table.add_column("朝代", width=6)
        table.add_column("笔记", width=10)
        self._reload()

    def _reload(self) -> None:
        conn = self.app.conn
        store = self.app.store
        self._poems = [repository.get(conn, pid) for pid in store.list_favorites()]
        self._poems = [p for p in self._poems if p is not None]
        table = self.query_one(DataTable)
        table.clear()
        for poem in self._poems:
            has_note = "✎" if store.get_note(poem.id) else ""
            table.add_row(poem.title, poem.author, poem.dynasty, has_note, key=poem.id)
        self.sub_title = f"共 {len(self._poems)} 首收藏"

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        poem_id = str(event.row_key.value)
        index = next((i for i, p in enumerate(self._poems) if p.id == poem_id), 0)
        self.app.push_screen(DetailScreen(self._poems[index], context=self._poems, index=index))

    def on_screen_resume(self) -> None:
        self._reload()
