# 仓库硬门槛（Stage 0 摸底 + 实施计划）

> [!IMPORTANT]
> 本计划仅覆盖零误报结构性硬门槛并接入 `pre-commit` hook。不改写作规范 warning、`templates/project-rules.md` 联动提醒、GitHub Actions CI 及宿主会话 Hook。当前未创建分支、未执行实施。

## 一、阶段 0 核实结论（真实存在性 + 存量基线）

环境实况：`python` 3.13.18、`cargo`、`git` 均可用；PowerShell `PATH` 无 `bash`、无 `pytest`；`core.hooksPath` 未设置；`db/` 仅含 `wiki.db`（无 `db/wiki-query`），`mcp/wiki-query/` 存在且含 12 个 `.rs` 测试。

| # | 条目 | 规则出处核实 | 存量扫描结果 | 零误报裁决 |
|---|---|---|---|---|
| 1 | `sources/` 根目录禁放杂文件，归入 8 个白名单子目录 | 存在（[AGENTS.md](../../AGENTS.md#L52-L63)） | 0 违规文件、0 越界目录、0 缺目录 | 纳入硬门槛 |
| 2 | 禁删 `sources/` 与 `templates/`；禁在 `templates/` 新建 | 存在（[AGENTS.md](../../AGENTS.md#L9-L11)） | 工作区干净 | 纳入硬门槛（查 `git diff --cached --name-status`） |
| 3 | frontmatter 必填字段、`source` 带引号且不指临时 memory | 分散存在（[AGENTS.md](../../AGENTS.md#L88)；引号要求在 [templates/project-rules.md](../../templates/project-rules.md#L21)） | `wiki/` 137 个：缺字段 0，但 **9 个 `source` 未加引号**（含多链接）；`sources/` 84 个：1 个异构 YAML（`Codex记忆系统...` 使用 `title:` 与多行列表）、2 个 `source` 未加引号；正则搜 `memory` **误伤** 2 条官方文档 URL | 纳入硬门槛，但不做 `memory` 关键字模糊正则 |
| 4 | `[[wikilink]]` 与路径真实存在 | 存在（[AGENTS.md](../../AGENTS.md#L91)、[AGENTS.md](../../AGENTS.md#L157)） | `wiki/`+`rules/`+`AGENTS.md`+`MEMORY.md`+`CLAUDE.md`：**0 断链**。`sources/`：8 个 `[[wikilink]]` + 17 个 `[text](path)` 疑似断链（多为外部项目地图或 `~/.claude/...`）。[.github/workflows/release.yml](../../.github/workflows/release.yml#L60-L66) 仍写 `db/wiki-query`（不存在）；[wiki/mimocode-mcp-config.md](../../wiki/mimocode-mcp-config.md#L46) 代码块亦含旧路径 | 纳入硬门槛，但排除 `sources/` 外部抄录地图与 `~/` 路径 |
| 5 | `wiki/` 页面均在 `wiki/_index.md` 登记 | 存在（[AGENTS.md](../../AGENTS.md#L156)） | 137 页，0 未登记 | 纳入硬门槛 |
| 6 | 脚注配对、含 `L起始行-结束行`、行号不越界 | 存在（[AGENTS.md](../../AGENTS.md#L128-L134)） | `wiki/` 1 处未引用定义（`wiki/agents-md-claude-md.md` `[^3]`）；1 处 `[[wiki/ecc]]` 缺行号（非 sources 引用）；0 行号越界 | 纳入硬门槛，但 `L行号` 只校验指向 `sources/` 的脚注 |
| 7 | 禁 HTML 标签（跳过代码块/行内代码/注释） | 存在（[AGENTS.md](../../AGENTS.md#L103)） | 0 命中 | 纳入硬门槛 |
| 8 | 禁明文 token 与 `credential.helper store` | 存在（[AGENTS.md](../../AGENTS.md#L235-L254)） | `credential.helper` 为 `manager`；工作区 1 处占位示例 `wiki/git-quick-reference.md:101`（`username:password@...`） | 纳入硬门槛，改用 Python 实现；仅拦高置信 token 前缀与 git 配置 |
| 9 | `MEMORY.md` ≤200 行、条目行 ≤150 字符 | 存在（[MEMORY.md](../../MEMORY.md#L5)） | 43 行，0 超长 | 纳入硬门槛 |
| 10 | `mcp/wiki-query/`、`tests/` 回归测试 | **一半真实、一半遗留**：`mcp/wiki-query/` 真实；[tests/conftest.py](../../tests/conftest.py#L6) 指向不存在的 `CLI/Python`，且未装 `pytest` | 未运行 `cargo test`（只读阶段） | 仅在 staged 触及 `mcp/wiki-query/` 时跑 `cargo test`；**不接入** `pytest` |

### 阶段 0 顺带发现的 3 个存量工具/CI 缺陷

- A. [.github/workflows/release.yml](../../.github/workflows/release.yml#L60-L66)：`db/wiki-query` 不存在，源码在 `mcp/wiki-query/`。
- B. [scripts/git-token-check.sh](../../scripts/git-token-check.sh#L23)：使用 `grep -rlE ... -g '!.git'`（`-g` 为 `rg` 参数，非 `grep` 参数）。
- C. [scripts/regenerate_index.py](../../scripts/regenerate_index.py#L263-L264)：`fix-frontmatter` 会剥离 `source:` 的引号（见第 263–264、348 行）。

## 二、实施架构与分支计划

1. **建分支**：从 `master` (`3a69616`) 新建分支 `feat/vault-hard-gates`，所有修改仅落在该分支。
2. **新增单一检查脚本** `scripts/check_vault.py`（纯 Python 标准库，零外部依赖）：
   - 支持 `--staged`（`pre-commit` 默认，仅检查本次 staged 改动 + 轻量全局约束，避免存量阻塞提交）和 `--all`（手动全库巡检）。
   - 每条报错统一输出：`[规则名] 文件:行号 — 问题原因 → 建议修法`。
   - 精确实现 10 项零误报规则：
     1. `sources/` 根目录仅允许 `_index.md`；一级子目录必须在 8 个白名单内。
     2. `git diff --cached --name-status`：`sources/` 与 `templates/` 禁 `D`；`templates/` 禁 `A`。
     3. frontmatter（对本次 staged 的 `wiki/*.md` 及非 `claude-code-system-prompts` 的 `sources/**/*.md`）：必含 frontmatter；`updated` 存在时须匹配 `YYYY-MM-DD`；`wiki/*.md` 必含 `name`、`description`、`source`；`source` 若以 `[[` 开头须带成对引号（兼容多行 YAML 列表解析，不误伤 `Codex记忆系统...` 类文件）。
     4. 断链与工作流路径（本次 staged 的 `wiki/`、`rules/`、`AGENTS.md`、`MEMORY.md`、`CLAUDE.md`）：检查 `[[wikilink]]` 与相对 `[text](path)` 是否存在（跳过占位符、代码块、外部 URL、`~/`）；若 staged 含 `.github/workflows/*.yml`，检查 `working-directory:` 路径存在。
     5. `wiki/_index.md`：本次 staged 含 `wiki/*.md` 时，校验所有非 `_index.md` 页面均出现在 `wiki/_index.md`。
     6. 脚注（本次 staged 的 `wiki/*.md`）：`[^n]` 引用与定义配对；仅对定义含 `[[sources/...]]` 或解析到 `sources/` 文件的脚注校验 `L起始行-结束行` 与总行数不越界。
     7. HTML 标签（本次 staged 的 `wiki/*.md` 与非第三方 `sources/**/*.md`）：跳过 fenced code、inline code 和 HTML 注释后扫描常见 HTML 标签。
     8. 凭据检查：查 `git config --get credential.helper` 非 `store`、`remote.*.url` 不含 `user:pass@` 或 token；查 staged 新增行（`git diff --cached -U0` 的 `+` 行）是否命中 `gh[pousr]_[A-Za-z0-9]{20,}` 或 `github_pat_[A-Za-z0-9_]{20,}`。命中输出强制脱敏。
     9. `MEMORY.md`（仅 staged 触及 `MEMORY.md` 或 `--all` 时）：总行数 ≤200，以 `- ` 开头的条目行 ≤150 字符。
     10. `mcp/wiki-query/`：仅 staged 含 `mcp/wiki-query/` 改动时运行 `cargo test --manifest-path mcp/wiki-query/Cargo.toml`。
3. **新增并接入 `pre-commit` hook**：
   - 新增 `.githooks/pre-commit`（POSIX `sh`，调用 `python scripts/check_vault.py --staged`，无 `python` 时回退 `python3`）。
   - 执行 `git config --local core.hooksPath .githooks` 启用（不改全局 git 配置）。
4. **配套单测**：
   - 新增 `scripts/test_check_vault.py`（使用标准库 `unittest`，不依赖 `pytest`），为每条规则构造「合法放行 + 非法拦截」用例，使用 `tempfile.TemporaryDirectory` 建隔离临时仓库验证，不碰真实 `sources/`、`templates/`。
5. **验证步骤**：
   - 先跑 `python -m unittest scripts/test_check_vault.py` 确认全部用例通过。
   - 在临时测试仓库验证 `.githooks/pre-commit` 实际拦截非法提交、放行合法提交。
   - 在本仓库运行 `python scripts/check_vault.py --all`，核对报告与阶段 0 基线一致（不因存量误报）。
   - 在分支上运行 `git status` / `git diff` 核查改动范围最小，按要求停在分支上等待确认是否合并或推送。

## 三、暂定不做项（遵守本次边界）

- 不加写作规范句长/禁词 warning。
- 不加 `templates/project-rules.md` 同步提醒。
- 不加 GitHub Actions CI。
- 不接 `tests/` 遗留的 `pytest` 目录。
- 不在本分支顺手改写 `sources/` 外部抄录地图的断链。

## 四、需你确认后开分支执行

1. **规则口径**：上面 10 项零误报豁免边界（尤其是排除 `sources/` 外部抄录断链、`source` 不做 `memory` 关键字正则、`L行号` 只检 `sources/` 脚注、`cargo test` 仅改动 `mcp/wiki-query/` 时触发）是否同意？
2. **存量缺陷处置**：阶段 0 顺带发现的 A/B/C 三个缺陷（`release.yml`、`git-token-check.sh`、`regenerate_index.py`）和存量 9 个未加引号 `source` + 1 个未引用脚注 `[^3]`，是**本次保持不动**，还是**一并在新分支修复**？
