"""生成 README 展示用的 TUI 截图（无需真实终端，Textual 无头渲染 SVG）。

用法：python scripts/make_screenshot.py [输出路径]
默认输出到 docs/screenshot.svg（GitHub 可直接渲染）
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from shiyun import config
from shiyun.data import db, repository
from shiyun.state.store import StateStore
from shiyun.tui.app import PoetryApp
from shiyun.tui.screens.detail import DetailScreen


def _find_poem(conn, collection, author=None, title_kw=None, rhythmic=None):
    """按 数据集/作者/标题关键词/词牌 精确定位一首诗。"""
    for poem in repository.list_poems(conn, collection=collection, author=author, limit=5000):
        if title_kw and title_kw not in poem.title:
            continue
        if rhythmic and poem.rhythmic != rhythmic:
            continue
        return poem
    return None


def _pick_poem(conn):
    """挑一首展示效果好的名篇。"""
    picks = [
        (dict(collection="宋词", author="蘇軾", title_kw="水調歌頭"), "宋词·苏轼《水调歌头·明月几时有》"),
        (dict(collection="宋词", author="李清照", rhythmic="聲聲慢"), "宋词·李清照《声声慢》"),
        (dict(collection="全唐诗", author="李白", title_kw="將進酒"), "全唐诗·李白《将进酒》"),
        (dict(collection="全唐诗", author="李白", title_kw="靜夜思"), "全唐诗·李白《静夜思》"),
    ]
    for kwargs, label in picks:
        poem = _find_poem(conn, **kwargs)
        if poem:
            return poem, label
    return None, ""


async def main(out_path: Path) -> None:
    conn = db.connect(config.POEMS_DB)
    store = StateStore(config.STATE_DB)
    app = PoetryApp(conn, store)
    async with app.run_test(size=(120, 36)) as pilot:
        await pilot.pause()
        poem, label = _pick_poem(conn)
        if poem is None:
            print("错误：语料库为空，请先运行 python -m shiyun build")
            return
        print(f"截图对象：{label}（{len(poem.lines)} 行）")
        app.push_screen(DetailScreen(poem))
        await pilot.pause()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        app.save_screenshot(str(out_path))
        print(f"已保存截图：{out_path}")
    conn.close()
    store.close()


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else PROJECT / "docs" / "screenshot.svg"
    asyncio.run(main(out))
