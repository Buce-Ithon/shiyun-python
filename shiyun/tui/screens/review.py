"""背诵复习屏：卡片式逐句回忆 → 0-5 评分 → SM-2 排期。"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.events import Key
from textual.screen import Screen
from textual.widgets import Footer

from shiyun.core.models import Poem
from shiyun.data import repository

from ..widgets.poem_view import PoemView

_GRADE_HINT = "评分：0 忘光  1 记一点  2 记错  3 勉强  4 清楚  5 流利　|　s 跳过本首"


class ReviewScreen(Screen):
    BINDINGS = [
        ("space", "reveal", "逐句揭示"),
        ("s", "skip", "跳过"),
    ]

    def __init__(self):
        super().__init__()
        self._queue: list[Poem] = []
        self._index = 0
        self._revealed = 0
        self._grading = False
        self._view = PoemView()

    def compose(self) -> ComposeResult:
        yield VerticalScroll(self._view, id="review-scroll")
        yield Footer()

    def on_mount(self) -> None:
        self._load()

    def on_screen_resume(self) -> None:
        self._load()

    def _load(self) -> None:
        ids = self.app.store.due_reviews()
        self._queue = [p for p in (repository.get(self.app.conn, pid) for pid in ids) if p is not None]
        self._index = 0
        self._revealed = 0
        self._grading = False
        if not self._queue:
            self._view.show_poem(None)
            self.sub_title = "今日没有待复习的诗 —— 去 浏览/搜索/每日 里按 r 加入背诵计划"
        else:
            self._show_current()

    def _has_current(self) -> bool:
        """当前是否有一首可操作的诗（防止复习完毕后越界）。"""
        return 0 <= self._index < len(self._queue)

    def _show_current(self) -> None:
        if not self._has_current():
            return
        poem = self._queue[self._index]
        if self._grading:
            self._view.show_poem(poem)
            self.sub_title = f"[{self._index + 1}/{len(self._queue)}]《{poem.title}》  {_GRADE_HINT}"
        else:
            self._view.show_blank(poem, self._revealed)
            self.sub_title = (
                f"[{self._index + 1}/{len(self._queue)}]《{poem.title}》"
                f"  已揭示 {self._revealed}/{len(poem.lines)} 行 · 空格揭示"
            )

    # ---- 揭示 / 跳过 ----

    def action_reveal(self) -> None:
        if self._grading or not self._has_current():
            return
        poem = self._queue[self._index]
        self._revealed += 1
        if self._revealed >= len(poem.lines):
            self._grading = True
        self._show_current()

    def action_skip(self) -> None:
        if not self._has_current():
            return
        self._next()

    # ---- 评分（在评分阶段拦截数字键）----

    def on_key(self, event: Key) -> None:
        if not self._grading or not self._has_current():
            return
        if event.key in "012345":
            self._grade(int(event.key))
            event.stop()

    def _grade(self, grade: int) -> None:
        if not self._has_current():
            return
        poem = self._queue[self._index]
        result = self.app.store.grade(poem.id, grade)
        if grade >= 3:
            self.app.notify(f"《{poem.title}》{result.interval_days:.0f} 天后复习")
        else:
            self.app.notify("没关系，明天再试一次")
        self._next()

    def _next(self) -> None:
        self._index += 1
        self._revealed = 0
        self._grading = False
        if self._index >= len(self._queue):
            self._view.show_poem(None)
            self.sub_title = "本组复习完毕 🎉 去 浏览/搜索/每日 里加更多诗，或按 b 返回浏览"
            return
        self._show_current()
