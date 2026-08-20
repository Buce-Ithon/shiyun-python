"""路径配置：语料目录、数据库、用户状态目录。

约定（所有数据都留在当前目录下）：
- 语料目录默认指向当前目录下的 chinese-poetry/，可用 SHIYUN_CORPUS 覆盖
- 数据库与学习状态默认放当前目录的 .shiyun/，可用 SHIYUN_DATA_DIR 覆盖
"""

from __future__ import annotations

import os
from pathlib import Path


def _data_dir() -> Path:
    override = os.environ.get("SHIYUN_DATA_DIR")
    if override:
        return Path(override).expanduser()
    return Path.cwd() / ".shiyun"


DATA_DIR = _data_dir()
POEMS_DB = DATA_DIR / "poems.db"
STATE_DB = DATA_DIR / "state.db"


def corpus_dir(override: str | Path | None = None) -> Path:
    """返回语料根目录。"""
    if override is not None:
        return Path(override).expanduser()
    env = os.environ.get("SHIYUN_CORPUS")
    if env:
        return Path(env).expanduser()
    # 默认：当前工作目录下的 chinese-poetry/
    return Path.cwd() / "chinese-poetry"


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
