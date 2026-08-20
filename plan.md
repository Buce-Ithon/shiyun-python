# 诗云（shiyun）规划文档

> 中文诗歌 TUI 学习工具 · 基于 chinese-poetry 开源语料
> 技术栈：**Python + Textual**　语言环境：Python 3.14.4 / Windows 11（Windows Terminal）

---

## 一、项目背景与目标

做一个终端里的诗歌学习工具，语料来自开源数据集 `chinese-poetry`（`D:\Projects\shiyun-python\chinese-poetry`，约 190MB 原始 JSON、40 万+ 条记录）。核心价值在**学习功能**的迭代（背诵、复习、笔记、每日一诗），而非性能，因此选 Python + Textual。

V1 功能范围（已与用户确认）：
1. **浏览 + 搜索** — 按诗集/作者/词牌浏览；标题、作者、全文搜索
2. **每日一诗 + 随机** — 每天固定推送一首（日期哈希），随机漫步切换
3. **收藏 + 笔记** — 学习数据存用户目录，与只读语料分离
4. **背诵 + 间隔复习** — 逐句回忆、评分进 SM-2 排期

## 二、语料数据分析（探查结论）

| 数据集 | 形态 | 字段 | 说明 |
|---|---|---|---|
| 全唐诗 | list，313 文件，~326k 条 | `author, paragraphs[], title, id` | `poet.song.*`(255) 与 `poet.tang.*`(58) 混在一个目录，**内容都是唐诗**，全部导入 |
| 宋词 | list，~23k 条 | `author, paragraphs[], rhythmic, id` | `rhythmic` 为词牌 |
| 御定全唐詩 | ~20MB OCR 版 | 同全唐诗 | 与全唐诗重复 → **默认跳过**（`--include-yuding` 才导入） |
| 诗经 | 305 条 | `title, chapter, section, content[]` | 字段是 `content` 非 `paragraphs` |
| 楚辞 | 65 条 | `title, section, author, content[]` | |
| 论语 / 四书五经 | 20 条 / 3 文件 | `{chapter, paragraphs[]}` | list 与 dict 形态不一 |
| 蒙学 | 13 文件 | dict 形态、各文件结构不同 | baijiaxing 含 `origin[]`；dizigui 含 `content:[{chapter,paragraphs}]`，需逐个适配 |
| 元曲 | 1 文件 ~11k 条 | `dynasty, author, paragraphs[], title` | 自带 `dynasty`（"yuan"） |
| 幽梦影 | 219 条 | `content, comment[]` | 格言体 |
| 纳兰性德 | 258 条 | `title, para[], author` | 字段是 `para` |
| 五代诗词 | 花间集/南唐子目录 | `rhythmic, notes, paragraphs, author, title` | |
| rank/ strains/ | 嵌套目录 | — | 排行榜、名句补充数据 → V1 不纳入 |

**统一化难点**：字段名不统一（`paragraphs/content/para`）；顶层可能是 list 或 dict；部分数据无 `id`、无 `author`（曹操诗集）；`dynasty` 需按数据集推导。→ 需要**一次性导入器**把 JSON 归一化进 SQLite。

## 三、技术选型对比

| | **Python + Textual** ✅ | **Rust + Ratatui** | **Go + Bubble Tea** |
|---|---|---|---|
| 开发速度 | 最快（JSON/sqlite 皆标准库） | 慢 3-5 倍 | 中 |
| TUI 美观度 | 最强（Rich 对 CJK 全角对齐支持最好） | 好 | 一般 |
| 中文宽度对齐 | 自动处理 | `unicode-width` 手动 | 手动 |
| 产物形态 | 需 Python 环境（pipx 安装） | 单二进制零依赖 | 单二进制 |
| 启动速度 | ~400ms | 毫秒级 | 毫秒级 |

**选 Python + Textual**：学习工具核心价值在功能迭代；Textual 是当前最现代的 TUI 框架（Rich 作者出品），CJK 渲染好；JSON/sqlite 零摩擦。

## 四、架构设计

分层：**一次性导入器（ingest）→ 数据访问层（data）→ 纯逻辑核心（core）→ Textual TUI（tui）**。

- TUI 不直接碰 JSON，只查 SQLite（启动快、内存 20MB 级）
- 学习状态（收藏/笔记/复习）单独存用户目录，与只读语料分离
- 每日一诗 / 随机 / SM-2 做成纯函数，可单测

```
D:\Projects\shiyun-python\
├── shiyun/
│   ├── __init__.py
│   ├── __main__.py            # python -m shiyun
│   ├── cli.py                 # argparse: build / tui(默认)
│   ├── config.py              # 路径: 语料目录、DB、用户状态目录
│   ├── ingest/
│   │   ├── adapters.py        # 每个数据集一个 adapter → 归一化 Poem
│   │   └── build.py           # 扫描、幂等建库、去重、统计
│   ├── data/
│   │   ├── db.py              # 连接、建表、迁移
│   │   ├── repository.py      # 查询接口
│   │   └── search.py          # FTS5 中文搜索
│   ├── core/
│   │   ├── models.py          # Poem 统一模型
│   │   ├── daily.py           # 每日一诗（日期哈希）
│   │   └── spaced_repetition.py  # SM-2（纯函数）
│   ├── state/
│   │   └── store.py           # 收藏/笔记/复习 CRUD
│   └── tui/
│       ├── app.py             # PoetryApp
│       ├── screens/           # browse/search/daily/favorites/review/detail
│       └── widgets/poem_view.py
├── pyproject.toml
├── requirements.txt
├── plan.md
└── README.md
```

## 五、详细实施方案

### 5.1 统一数据模型（core/models.py）

```python
@dataclass
class Poem:
    id: str          # 稳定 id = sha1("collection|title|author|首句")[:16]
    collection: str  # 全唐诗 / 宋词 / 诗经 / ...
    title: str
    author: str
    dynasty: str     # 数据集映射表推导（宋词→宋、元曲→自带、曹操→汉末…）
    rhythmic: str    # 词牌
    chapter: str     # 诗经篇名 / 论语篇名
    section: str
    lines: list[str] # 原始分段（展示）
    text: str        # "\n".join(lines)
    notes: str       # 注解/prologue/comment
```

### 5.2 SQLite Schema（poems.db，只读语料库）

```sql
CREATE TABLE poems (
    id         TEXT PRIMARY KEY,
    collection TEXT NOT NULL,
    title      TEXT NOT NULL,
    author     TEXT DEFAULT '',
    dynasty    TEXT DEFAULT '',
    rhythmic   TEXT DEFAULT '',
    chapter    TEXT DEFAULT '',
    section    TEXT DEFAULT '',
    lines      TEXT NOT NULL,      -- JSON array
    text       TEXT NOT NULL,
    notes      TEXT DEFAULT ''
);
CREATE INDEX idx_poems_collection ON poems(collection);
CREATE INDEX idx_poems_author     ON poems(author);
CREATE INDEX idx_poems_title      ON poems(title);
CREATE INDEX idx_poems_rhythmic   ON poems(rhythmic);
CREATE VIRTUAL TABLE poems_fts USING fts5(search_text);
```

**中文搜索方案**：FTS5 的 `unicode61` 把连续汉字当一个 token，子串搜不到。→ 导入时生成 `search_text` = 标题/作者/正文**逐字符插空格**（`床 前 明 月 光`）；查询端同样逐字符插空格后 phrase `MATCH`。任意长度（含 2 字）"明月"都能命中；`LIKE` 兜底。

### 5.3 学习状态库（~/.poetry/state.db）

```sql
CREATE TABLE favorites(poem_id TEXT PRIMARY KEY, created_at TEXT);
CREATE TABLE notes(poem_id TEXT PRIMARY KEY, body TEXT, updated_at TEXT);
CREATE TABLE reviews(poem_id TEXT PRIMARY KEY, due_at TEXT, interval_days REAL, ease REAL, reps INT);
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
```

路径：`~/.poetry/` 下 `poems.db` + `state.db`；语料默认 `./chinese-poetry`；均可用 `--corpus` / 环境变量覆盖。

### 5.4 每日一诗（确定性）

日期哈希 → `count = COUNT(*)` → `offset = hash % count` → `ORDER BY rowid LIMIT 1 OFFSET ?`。导入顺序确定则 rowid 稳定，同日期结果可复现。

### 5.5 SM-2 间隔复习

`review(grade: 0..5, interval, ease, reps) -> (new_interval, new_ease, new_reps)` 经典 SM-2 公式，纯函数。TUI 内按 0-5 键评分，`due_at` 写回 state.db。

### 5.6 TUI 界面

- **布局**：左侧导航树（诗集）｜中间正文区｜底部 Footer 快捷键；顶部搜索栏
- **Screens**：Browse（树→列表→详情）、Detail（`f`收藏 `n`笔记 `r`加入背诵 `j/k`上下首）、Search（输入即搜）、Daily（今日诗）、Favorites、Review（遮住逐句回忆 → 0-5 评分）
- **快捷键**：`/` 搜索、`d` 每日、`b` 浏览、`f` 收藏、`r` 复习、`q` 返回/退出、`?` 帮助

### 5.7 实现步骤

1. 脚手架：`pyproject.toml` + `requirements.txt`（textual）+ 包骨架；`pip install textual`
2. ingest：`models.py` → `adapters.py`（含 dict 形态/字段差异处理）→ `build.py`（幂等建库、去重、默认排除御定、打印统计）
3. data：`db.py` → `repository.py` → `search.py`
4. core：`daily.py` → `spaced_repetition.py`
5. state：`store.py`
6. tui：`poem_view.py` → screens → `app.py`
7. cli：`cli.py` + `__main__.py`，首次运行自动建库
8. 测试 + 冒烟

## 六、验证方式

- `python -m shiyun build` → 打印各数据集导入统计
- pytest：adapters 归一化（含 dict 形态）、search（"明月"/"静夜思"命中）、daily 确定性、SM-2 边界
- `python -m shiyun` 启动 TUI，人工冒烟：浏览唐诗 → 详情 → 收藏 → `/明月` 搜索 → `d` 每日 → `r` 背诵评分
