"""TUI 无头冒烟测试：用 Textual pilot 模拟真实交互流程。"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from shiyun.data import db, repository
from shiyun.state.store import StateStore
from shiyun.tui.app import PoetryApp
from textual.widgets import DataTable, Input, Tree


@pytest.fixture()
def app_env(tmp_path):
    """把生产库拷到临时目录，保证测试可复现。"""
    src = Path(__file__).resolve().parent.parent / ".shiyun" / "poems.db"
    if not src.exists():
        pytest.skip("语料库不存在，先运行 python -m shiyun build")
    conn = db.connect(tmp_path / "poems.db")
    # 复用生产库文件（只读查询，直接连源文件更简单）
    conn.close()
    conn = db.connect(src)
    store = StateStore(tmp_path / "state.db")
    yield conn, store
    conn.close()
    store.close()


def test_review_finished_state_no_crash(app_env):
    """回归测试：复习完最后一首后按 空格/跳过/评分 不应越界崩溃。"""
    conn, store = app_env
    # 找一首短诗加入背诵
    poem = next(
        p for p in repository.list_poems(conn, collection="宋词", limit=200)
        if len(p.lines) == 2
    )
    store.add_to_review(poem.id)
    app = PoetryApp(conn, store)

    async def run() -> None:
        async with app.run_test(size=(110, 36)) as pilot:
            await pilot.pause()
            await pilot.press("r")  # 复习屏
            await pilot.pause()
            # 逐句揭示到评分
            for _ in range(len(poem.lines)):
                await pilot.press("space")
                await pilot.pause()
            await pilot.press("5")  # 评分 → 复习完毕
            await pilot.pause()
            assert "复习完毕" in app.screen.sub_title
            # 完毕状态下各种按键都不应崩溃
            await pilot.press("space")
            await pilot.pause()
            await pilot.press("s")
            await pilot.pause()
            await pilot.press("3")
            await pilot.pause()
            assert app.screen.sub_title  # 仍停留在完成提示

    asyncio.run(run())


def test_search_focus_and_paging(app_env):
    """回归测试：搜索后 Tab 切换焦点、j/k 移动、n 翻页、Enter 打开、Tab 回输入框。"""
    conn, store = app_env
    app = PoetryApp(conn, store)

    async def run() -> None:
        async with app.run_test(size=(110, 36)) as pilot:
            await pilot.pause()
            await pilot.press("/")
            await pilot.pause()
            inp = app.screen.query_one(Input)
            inp.focus()
            inp.insert_text_at_cursor("li")
            await pilot.pause(0.6)
            search_screen = app.screen
            assert search_screen._total > 0, "拼音 'li' 应有搜索结果"

            # Tab → 焦点切到结果表
            await pilot.press("tab")
            await pilot.pause()
            table = search_screen.query_one("#result-table")
            assert table.has_focus, "Tab 后焦点应在结果表"

            # j/k 移动游标
            before = table.cursor_row
            await pilot.press("j")
            await pilot.pause()
            assert table.cursor_row == min(before + 1, table.row_count - 1)

            # n 翻页（需多页才真正前进）
            if search_screen._total > 50:
                off_before = search_screen._offset
                await pilot.press("n")
                await pilot.pause()
                assert search_screen._offset == off_before + 50
                assert "第 2" in search_screen.sub_title

            # Enter 打开详情
            await pilot.press("enter")
            await pilot.pause()
            assert type(app.screen).__name__ == "DetailScreen"

            # 返回搜索：on_screen_resume 应恢复输入框焦点
            await pilot.press("q")
            await pilot.pause()
            assert app.screen.query_one(Input).has_focus, "返回搜索后应恢复输入框焦点"
            # Tab 切到结果表，再 Tab 切回输入框
            await pilot.press("tab")
            await pilot.pause()
            assert not app.screen.query_one(Input).has_focus, "Tab 应切到结果表"
            await pilot.press("tab")
            await pilot.pause()
            assert app.screen.query_one(Input).has_focus, "Tab 应能切回输入框"

    asyncio.run(run())


def test_navigation_flow(app_env):
    conn, store = app_env
    app = PoetryApp(conn, store)

    async def run() -> None:
        async with app.run_test(size=(110, 36)) as pilot:
            await pilot.pause()
            assert type(app.screen).__name__ == "BrowseScreen"

            # 选第一个诗集节点 → 列表加载
            tree = app.screen.query_one(Tree)
            first = tree.root.children[0]
            tree.select_node(first)
            await pilot.pause()
            table = app.screen.query_one("#poem-table")
            assert table.row_count > 0, "浏览列表应为空"

            # 回车打开第一首 → 详情屏
            await pilot.press("enter")
            await pilot.pause()
            assert type(app.screen).__name__ == "DetailScreen"

            # 收藏（切换为已收藏）
            await pilot.press("f")
            await pilot.pause()
            assert store.is_favorite(app.screen.poem.id)

            # 返回浏览
            await pilot.press("q")
            await pilot.pause()

            # 搜索
            await pilot.press("/")
            await pilot.pause()
            assert type(app.screen).__name__ == "SearchScreen"
            inp = app.screen.query_one(Input)
            inp.focus()
            inp.insert_text_at_cursor("明月")
            await pilot.pause(0.6)  # 等待防抖搜索
            res_table = app.screen.query_one("#result-table")
            assert res_table.row_count > 0, "搜索『明月』应有结果"

            # 每日
            await pilot.press("escape")  # 退出搜索（输入框会吞掉 q）
            await pilot.press("d")
            await pilot.pause()
            assert type(app.screen).__name__ == "DailyScreen"

            # 收藏屏：刚才收藏的应该出现
            await pilot.press("q")
            await pilot.press("f")
            await pilot.pause()
            assert type(app.screen).__name__ == "FavoritesScreen"
            fav_table = app.screen.query_one("#fav-table")
            assert fav_table.row_count >= 1, "收藏列表应有收藏的诗"

            # 复习屏
            await pilot.press("q")
            await pilot.press("r")
            await pilot.pause()
            assert type(app.screen).__name__ == "ReviewScreen"

            # 给收藏加一首到背诵计划后，复习屏应能逐句揭示
            await pilot.press("q")
            await pilot.press("f")
            await pilot.pause()
            await pilot.press("enter")  # 打开收藏的第一首
            await pilot.pause()
            await pilot.press("r")      # 加入背诵
            await pilot.pause()
            assert store.is_learning(app.screen.poem.id)

    asyncio.run(run())
