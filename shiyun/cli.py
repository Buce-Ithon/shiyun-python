"""命令行入口：python -m shiyun  /  shiyun 子命令。

子命令：
    （无）     启动 TUI（语料库不存在时先自动构建）
    build      重建语料数据库
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from shiyun import config
from shiyun.data import db
from shiyun.state.store import StateStore


def _ensure_db(corpus: Path) -> None:
    """语料库不存在则自动构建。"""
    if config.POEMS_DB.exists():
        return
    print("首次使用：正在构建语料库（约 40 万条），请稍候…")
    from shiyun.ingest.build import build

    stats = build(corpus)
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print(f"完成，共 {sum(stats.values())} 条。")


_CORPUS_HINT = """语料库 chinese-poetry 不在仓库内，请先获取（约 465MB）：
    git clone https://github.com/chinese-poetry/chinese-poetry
  然后放在当前目录，或用 --corpus PATH 指定其位置。"""


def _check_corpus(corpus: Path) -> bool:
    """语料目录不存在时给出指引。"""
    if corpus.is_dir():
        return True
    print(f"错误：找不到语料目录 {corpus}")
    print(_CORPUS_HINT)
    return False


def cmd_build(args: argparse.Namespace) -> int:
    from shiyun.ingest.build import build

    corpus = config.corpus_dir(args.corpus)
    if not _check_corpus(corpus):
        return 1
    stats = build(
        corpus,
        include_yuding=args.include_yuding,
        limit_per_collection=args.limit,
    )
    for k, v in stats.items():
        print(f"{k}: {v}")
    print(f"总计: {sum(stats.values())}")
    return 0


def cmd_tui(args: argparse.Namespace) -> int:
    corpus = config.corpus_dir(args.corpus)
    if not _check_corpus(corpus):
        return 1
    _ensure_db(corpus)

    from shiyun.tui.app import PoetryApp

    conn = db.connect(config.POEMS_DB)
    store = StateStore(config.STATE_DB)
    app = PoetryApp(conn, store)
    try:
        app.run()
    finally:
        conn.close()
        store.close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shiyun",
        description="诗云 — 终端里的中文诗歌学习工具",
    )
    parser.add_argument("--corpus", help="chinese-poetry 语料目录（默认 ./chinese-poetry）")
    sub = parser.add_subparsers(dest="command")

    p_build = sub.add_parser("build", help="重建语料数据库")
    p_build.add_argument("--corpus", default=argparse.SUPPRESS, help="chinese-poetry 语料目录（默认 ./chinese-poetry）")
    p_build.add_argument("--include-yuding", action="store_true", help="一并导入御定全唐詩")
    p_build.add_argument("--limit", type=int, default=None, help="每数据集仅导入前 N 条（调试用）")

    args = parser.parse_args(argv)
    if args.command == "build":
        return cmd_build(args)
    return cmd_tui(args)


if __name__ == "__main__":
    sys.exit(main())
