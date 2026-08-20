"""浏览屏：左侧诗集/作者树 → 右侧诗歌列表 → 回车进详情。"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import DataTable, Footer, Tree
from textual.widgets.tree import TreeNode

from shiyun.core.models import Poem
from shiyun.data import repository

from .detail import DetailScreen

_PAGE = 200


class BrowseScreen(Screen):
    BINDINGS = [
        ("tab", "cycle_focus", "切换 树/列表"),
        ("shift+tab", "cycle_focus", "切换 树/列表"),
        ("n", "next_page", "下一页"),
        ("p", "prev_page", "上一页"),
    ]

    def __init__(self):
        super().__init__()
        self._collection: str | None = None
        self._author: str | None = None
        self._page = 0
        self._poems: list[Poem] = []

    def compose(self) -> ComposeResult:
        with Horizontal():
            yield Tree("诗集", id="coll-tree")
            yield DataTable(id="poem-table")
        yield Footer()

    def on_mount(self) -> None:
        tree = self.query_one(Tree)
        tree.show_root = False
        self._build_tree(tree)
        table = self.query_one(DataTable)
        table.cursor_type = "row"
        table.zebra_stripes = True
        table.add_column("标题", width=28)
        table.add_column("作者", width=14)
        table.add_column("朝代", width=6)

    # ---- 左侧树 ----

    def _build_tree(self, tree: Tree) -> None:
        for name, count in repository.collections(self.app.conn):
            node = tree.root.add(f"{name}  ({count})", data=("collection", name))
            for author, n in repository.authors(self.app.conn, name):
                node.add_leaf(f"    {author}  ({n})", data=("author", author))

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        node: TreeNode = event.node
        data = node.data
        if not data:
            return
        kind, value = data
        if kind == "collection":
            self._collection = value
            self._author = None
        else:
            self._author = value
        self._page = 0
        self._load()

    # ---- 右侧列表 ----

    def _load(self) -> None:
        conn = self.app.conn
        self._poems = repository.list_poems(
            conn,
            collection=self._collection,
            author=self._author,
            offset=self._page * _PAGE,
            limit=_PAGE,
        )
        table = self.query_one(DataTable)
        table.clear()
        for poem in self._poems:
            table.add_row(poem.title, poem.author, poem.dynasty, key=poem.id)
        total = repository.count(conn)
        ctx = self._author or self._collection or "全部"
        self.sub_title = f"{ctx} · 第 {self._page + 1} 页（{len(self._poems)} 条，n/p 翻页）"
        # 选中诗集/作者后，焦点自动移到列表，回车即可打开
        table.focus()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        poem_id = str(event.row_key.value)
        poems = self._poems
        index = next((i for i, p in enumerate(poems) if p.id == poem_id), 0)
        self.app.push_screen(DetailScreen(poems[index], context=poems, index=index))

    def action_cycle_focus(self) -> None:
        tree = self.query_one(Tree)
        table = self.query_one(DataTable)
        if tree.has_focus:
            table.focus()
        else:
            tree.focus()

    def action_next_page(self) -> None:
        self._page += 1
        self._load()

    def action_prev_page(self) -> None:
        if self._page > 0:
            self._page -= 1
            self._load()
