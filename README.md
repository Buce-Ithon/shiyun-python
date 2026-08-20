# 诗云（shiyun）

终端里的中文诗歌学习工具，基于开源语料 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)（约 34 万首/篇，含全唐诗、宋词、诗经、楚辞、元曲、论语、蒙学等）。

```
  全唐诗  ·  311427 条      宋词  ·  20993 条
  诗经  ·  305 条           元曲  ·  10904 条
  ……  总计 344,999 条
```

## 功能

- **浏览** — 按诗集 → 作者 两级树浏览，分页列表
- **搜索** — 标题/作者/全文即输即搜（FTS5 中文逐字索引，`明月`、`床前看月光`、`李白` 都能搜）
- **拼音搜索** — 标题/作者拼音及首字母，如 `libai`、`Lǐ Bái`、`lb`、`jingyesi`
- **每日一诗 + 随机** — 同一日期永远得到同一首诗，可复现、可分享
- **收藏 + 笔记** — 学习数据存在 `.shiyun/state.db`，与只读语料分离
- **背诵 + 间隔复习** — 卡片式逐句揭示 → 0-5 评分 → SM-2 排期

## 安装

需要 Python 3.11+。

```bash
pip install -r requirements.txt
# 或 pip install -e .
```

## 使用

```bash
# 首次使用：构建语料库（约 40 万条，构建一次即可）
python -m shiyun build

# 启动 TUI（语料库已存在则直接启动）
python -m shiyun
```

快捷键：

| 键 | 功能 |
|---|---|
| `b` | 浏览（主页） |
| `/` | 搜索 |
| `d` | 每日一诗 |
| `f` | 收藏列表 |
| `r` | 背诵复习 |
| `q` / `esc` | 返回 / 退出 |
| `?` | 帮助 |

搜索/浏览屏内：`Tab` 在输入框（或诗集树）与结果列表间切换焦点、`j/k` 移动、`n/p` 翻页、`Enter` 打开。
详情屏内：`f` 收藏、`n` 笔记（Ctrl+Enter 保存）、`r` 加入背诵、`j/k` 上/下一首。
复习屏内：`空格` 逐句揭示、`0-5` 评分、`s` 跳过。

## 路径与配置

| 项 | 默认 | 覆盖方式 |
|---|---|---|
| 语料目录 | `./chinese-poetry` | `--corpus PATH` 或环境变量 `SHIYUN_CORPUS` |
| 语料库 | `.shiyun/poems.db` | 环境变量 `SHIYUN_DATA_DIR` |
| 学习状态 | `.shiyun/state.db` | 同上 |

重建数据库：`python -m shiyun build`（幂等，可重复运行）。
御定全唐詩（OCR 版，与全唐诗重复）默认不导入：`python -m shiyun build --include-yuding`。

## 项目结构

```
shiyun/
├── ingest/     # 一次性导入器：异构 JSON → SQLite（字段名/形态归一化、去重）
├── data/       # 数据访问：db / repository / search（FTS5 中文搜索）
├── core/       # 纯逻辑：models / daily（每日一诗）/ spaced_repetition（SM-2）
├── state/      # 学习状态：收藏 / 笔记 / 复习
└── tui/        # Textual 界面：app / screens / widgets
```

## 开发

```bash
pip install pytest
python -m pytest tests/
```

## 数据来源

[chinese-poetry/chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)（MIT License），诗歌数据版权归原作者所有，仅作学习研究使用。
