# 更新日志

本项目所有显著变更都会记录在此文件，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。每次代码改动同步更新本文件。

## [未发布]

## [0.3.1] - 2026-08-20

### 修复
- **依赖缺失导致新用户无法构建**：`pypinyin` 未声明，已加入 `requirements.txt` 与 `pyproject.toml`（此前只装了 textual，应用在导入时即崩溃）
- **语料获取无指引**：`chinese-poetry` 不在仓库内（gitignore），`build` 缺语料时曾静默建空库；现 CLI 明确报错并提示 `git clone` 方式（`build` 与启动均校验）
- `--corpus` 现在可写在子命令之后（`python -m shiyun build --corpus PATH`）

### 文档
- README 重写「快速开始」：补充获取语料、构建、启动的完整四步；修正未实现的 `?` 帮助键；说明 Windows 建议使用 Windows Terminal；标注 `--limit` 会重建精简库
- README 升级为作品集展示版：徽章、功能表、技术栈、TUI 截图；新增 `scripts/make_screenshot.py`（Textual 无头渲染 SVG 截图，可复现）与 `docs/screenshot.svg`
- 准备 GitHub Release：wheel 已验证可构建、可安装（`dist/shiyun-0.3.1-py3-none-any.whl`）

## [0.3.0] - 2026-08-20

### 新增
- 搜索结果**分页**：`n`/`p` 翻页，标题栏显示「共 N 条 · 第 X/Y 页」；数据层 `search()` 增加
  `offset` 参数，新增 `search_count()` 统计总命中数（拼音与中文路径一致）
- 搜索屏**键盘切换焦点**：`Tab`/`Shift+Tab` 在输入框与结果表间切换；结果表聚焦时
  `j`/`k` 移动游标、`Enter` 打开详情
- 浏览屏同样支持 `Tab` 在诗集树与列表间切换

### 变更
- 搜索屏不再依赖鼠标点击选结果，纯键盘可完成"输入 → 切到结果 → 移动 → 打开"全流程

### 测试
- 新增 `tests/test_tui.py::test_search_focus_and_paging`（Tab 切换、j/k 移动、n 翻页、Enter 打开、返回后焦点恢复）

## [0.2.0] - 2026-08-20

### 新增
- 拼音搜索：标题/作者支持拼音与首字母匹配（`libai`、`Lǐ Bái`、`lb`、`jingyesi`、`jingye`）
  - 新增 `shiyun/core/pinyin.py`：pypinyin 封装，含声调剥离、拼音/首字母转换、查询识别
  - 语料库 `poems` 表新增 `pinyin` / `py_search` / `py_initials` 三列，`poems_fts` 扩展为
    `(search_text, search_pinyin, search_initials)` 三列
  - `search()` 自动识别纯字母输入并走 FTS5 列过滤匹配；中文搜索不受影响

### 变更
- 语料库 schema 升级，旧库不兼容，需重新 `python -m shiyun build`（库体积约 395MB → 516MB）
- 导入器优化：每首诗只调用一次 pypinyin，首字母由拼音推导

### 测试
- 新增 `tests/test_pinyin.py`（12 个用例：转换、识别、全拼/首字母/部分/带声调命中、中文不误判）

## [0.1.1] - 2026-08-20

### 修复
- 复习屏崩溃：复习完最后一首后按空格/跳过/数字键触发 `IndexError: list index out of range`
  - 根因：`_index` 越过队列末尾后 `action_reveal` 仍访问 `self._queue[self._index]`
  - 修复：新增 `_has_current()` 边界守卫，应用于揭示/跳过/评分所有入口

### 测试
- 新增 `tests/test_tui.py::test_review_finished_state_no_crash` 回归用例

## [0.1.0] - 2026-08-20

### 新增
- 首版功能（Python 3.14 + Textual TUI）：
  - **数据导入**：14 个数据集异构 JSON 归一化 → SQLite，含字段名差异（`paragraphs/content/para`）、
    list/dict 顶层形态、蒙学 4 层嵌套；去重；共 **344,999** 条（全唐诗 311,427 / 宋词 20,993 /
    元曲 10,904 / 诗经 305 等）
  - **浏览**：诗集 → 作者 两级树 + 分页列表（n/p 翻页）
  - **搜索**：标题/作者/全文即输即搜，FTS5 中文逐字符索引（`明月`、`床前看月光` 可命中）
  - **每日一诗 + 随机**：日期哈希确定性取诗，同日期可复现
  - **收藏 + 笔记**：学习数据存 `.shiyun/state.db`，与只读语料分离
  - **背诵 + 间隔复习**：卡片式逐句揭示 → 0-5 评分 → SM-2 排期
  - **TUI 导航**：`b` 浏览 / `/` 搜索 / `d` 每日 / `f` 收藏 / `r` 复习 / `q` 返回
- 配置文件：`plan.md`（架构规划）、`README.md`、`.gitignore`

### 已知事项
- `全唐诗` 为繁体 + 异文版本（如《静夜思》作「牀前**看**月光」），搜索简体字可能落空
- `御定全唐詩`（OCR 重复版）默认不导入，`build --include-yuding` 可开启
