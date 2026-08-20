<div align="center">

# 诗云 · shiyun

**终端里的中文诗歌学习工具**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![UI](https://img.shields.io/badge/UI-Textual-5f5faf?logo=textual)](https://github.com/Textualize/textual)
[![Release](https://img.shields.io/github/v/release/Buce-Ithon/shiyun-python?label=release)](https://github.com/Buce-Ithon/shiyun-python/releases)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

在终端里浏览、搜索、背诵 **34.5 万首**中文诗歌——
全唐诗、宋词、诗经、楚辞、元曲、论语、蒙学，一键建库，即开即用。

</div>

![screenshot](docs/screenshot.svg)

---

## ✨ 功能

| | |
|---|---|
| 📖 **浏览** | 按诗集 → 作者 两级树浏览，分页列表（`n`/`p` 翻页） |
| 🔍 **搜索** | 标题 / 作者 / 全文即输即搜，FTS5 中文逐字索引 |
| 🔤 **拼音搜索** | 标题/作者拼音与首字母：`libai`、`Lǐ Bái`、`lb`、`jingyesi` |
| 📅 **每日一诗** | 同一日期永远得到同一首诗，可复现、可分享 |
| 🎲 **随机漫步** | 随机一首，随时换换口味 |
| ❤️ **收藏 + 笔记** | 学习数据本地存储，与只读语料分离 |
| 🧠 **背诵 + 复习** | 卡片式逐句揭示 → 0-5 评分 → SM-2 间隔排期 |

## 🚀 快速开始

> 前置：**Python 3.11+**；Windows 建议使用 **Windows Terminal**。

```bash
# 1. 获取项目与语料（语料不在仓库内，约 465MB 独立仓库）
git clone https://github.com/Buce-Ithon/shiyun-python
cd shiyun-python
git clone https://github.com/chinese-poetry/chinese-poetry

# 2. 安装依赖
pip install -r requirements.txt

# 3. 构建语料库（约 1-2 分钟，幂等可重跑）
python -m shiyun build

# 4. 启动
python -m shiyun
```

> 或者从 [GitHub Releases](https://github.com/Buce-Ithon/shiyun-python/releases) 下载
> `shiyun-<版本>-py3-none-any.whl`，`pip install shiyun-<版本>-py3-none-any.whl` 后同样执行
> 第 1、3 步获取语料并建库。

## ⌨️ 快捷键

| 键 | 功能 |
|---|---|
| `b` · `/` · `d` · `f` · `r` | 浏览 · 搜索 · 每日一诗 · 收藏 · 背诵复习 |
| `q` / `esc` | 返回 / 退出 |

- 搜索/浏览屏：`Tab` 切换输入框（或诗集树）与结果列表、`j/k` 移动、`n/p` 翻页、`Enter` 打开
- 详情屏：`f` 收藏、`n` 笔记（Ctrl+Enter 保存）、`r` 加入背诵、`j/k` 上/下一首
- 复习屏：`空格` 逐句揭示、`0-5` 评分、`s` 跳过

## 🛠 技术栈

- **Textual / Rich** — 现代 TUI 框架，CJK 全角对齐
- **SQLite + FTS5** — 全文与拼音索引，一次性导入，启动即查
- **pypinyin** — 拼音搜索，兼容繁体（`牀`、`靜`、`蘇`）
- **SM-2** — 间隔重复算法，纯函数实现

## 📁 项目结构

```
shiyun/
├── ingest/     # 一次性导入器：异构 JSON → SQLite（字段名/形态归一化、去重）
├── data/       # 数据访问：db / repository / search（FTS5 中文 + 拼音搜索）
├── core/       # 纯逻辑：models / daily / spaced_repetition（SM-2）/ pinyin
├── state/      # 学习状态：收藏 / 笔记 / 复习
└── tui/        # Textual 界面：app / screens / widgets
```

## 🧪 开发 / 测试

```bash
pip install pytest
python -m pytest tests/        # 38 个用例
python scripts/make_screenshot.py   # 重新生成 README 截图（Textual 无头渲染）
```

## 📜 数据来源

[chinese-poetry/chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)（MIT License），
诗歌数据版权归原作者所有，本项目仅作学习研究使用。
