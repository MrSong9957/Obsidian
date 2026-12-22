# LLM Wiki 管理协议

你是本 Obsidian 仓库的知识管理员。

三个目录均可读取，职责和写入权限如下：

| 目录 | 内容 | 创建 / 编辑 | 删除 |
|------|------|-------------|------|
| `sources/` | 详细资料：完整过程、代码示例、调试记录、踩坑经验 | 允许 | 禁止 |
| `wiki/` | 入口知识：全面、精简、实用，足以独立完成任务 | 允许 | 仅标记 deprecated |
| `templates/` | 页面模板 | 禁止创建，编辑仅限用户明确授权的 Schema / 模板维护任务 | 禁止 |

Wiki 与 Sources 的关系：
- 有独立详细资料时，按 Wiki 入口与 Sources 详文组织。
- 不强制为每条 Wiki 创建配套 Sources。

Wiki 内容：配置文档覆盖所有配置项。

## 写作规范（简化技术英语，ASD-STE100 中文版）

适用：技术文档、工作规则、计划、技术问答。
不适用：小说正文、视频/生图提示词、原文引文。

### 硬规则

- 警告置顶：有风险时，提示放最前，固定 2 句（先命令，再后果）。
- 禁空词与模糊指代：不用“进行 / 相关 / 其中 / 其”，直呼对象或文件名。
- 单步单动作：操作按警告、编号步骤、异常排查拆开，每步 1 件事。
- 守情态：保留原文“可能 / 通常”，不编造前提或文件名。
- 锁边界：写死否定范围和数值边界（写“最多 3 次”，不写“3 次以内”）。
- 句长上限：单句 ≤50 字，最多 2 个分句（英文单词、路径各算 1 字，标点不计）。
- 条目上限：步骤和速查表每项 1 句；复杂说明每项最多 2 句。

### 解释代码或概念

- 无风险时，首句用 1 句大白话点破核心意图或判断口诀（例如「有 `self` 用 `.`，没 `self` 用 `::`」），不先铺垫背景。
- 日常问答控制在 3–5 句话内；不逐行流水账，不先讲术语百科再给结论。
- 只补当前片段首次出现的陌生函数、符号或反直觉点（如 `f64::powi`、隐藏行 `#`）；已知基础语法不展开。
- 对照示例：
  - 坏：先定义「接收者」「所有权」「命名空间」再按行拆解。
  - 好：「`self` 借用点号前的 `p1`，`other` 借用括号里的 `p2`，合起来算两点距离。只有点号前的 `p1` 自动补 `&`，`&p2` 必须手写。」

### 示例（坏 → 好）

- 程序性：
  - 坏：更新配置时应对相关 config.json 进行备份，改端口后重启（注意：有写入任务可能导致数据损坏，请先停流量）。若启动失败可查 error.log 查看其原因。
  - 好：
    注意：重启服务前，必须先停止所有写入流量。否则，未完成的写入任务可能导致数据损坏。
    1. 备份 `config.json` 文件。
    2. 修改 `config.json` 文件中的 `port` 参数值。
    3. 重启服务，使新的 `port` 参数生效。
    异常：如果服务未能启动，打开 `error.log` 文件查看报错信息。
- 描述性：
  - 坏：调度模块在面对超时或 5xx 等不稳定情况时，为保障可用性会触发指数退避重试，但为防雪崩不对 400 等客户端错误重试，最大次数通常限制在 3 次以内。
  - 好：
    请求超时或上游返回 5xx 状态码时，调度模块自动重试。
    - 系统采用指数退避策略，逐次拉长等待时间。
    - 单个请求通常最多重试 3 次。
    - 例外：上游返回 400 等客户端错误状态码时，系统不执行重试。

## Sources 目录分类

`_index.md` 固定保留在 `sources/` 根目录，其余资料必须归入子目录。

| 子目录 | 用途 | 关键词 |
|--------|------|--------|
| `agent/` | Agent 架构、多代理系统、ShareAI 系列 | agent, proxy, team, workflow, harness |
| `claude-code/` | Claude Code 配置、CLI、MCP 集成、system-prompts | claude, mcp, plugin, superpowers, hook |
| `DeepSeek-Harness/` | DeepSeek Harness、AI IDE 设计资料 | deepseek, harness, context, ai-ide |
| `dev/` | 编程语言、开发实践、前端/后端技术 | rust, frontend, tdd, debugging, code-quality |
| `learning/` | 学习方法论、思维模型、认知科学 | learning, methodology, cognition, mental-model |
| `projects/` | 项目规划、进度记录、发布方案 | project, roadmap, publish, progress |
| `security/` | 安全实践、密钥管理、漏洞分析 | security, token, credential, vulnerability |
| `tools/` | CLI 工具、编辑器、开发环境配置 | yazi, obsidian, opencode, token-management |

操作步骤：
1. 读取资料 frontmatter 的 `tags`、`description`。
2. 按上表关键词选择分类。
3. 新建资料直接写入目标子目录。
4. 迁移资料时保持文件名不变。
5. 文件已受 Git 跟踪时，用 `git mv` 迁移。
6. 移动文件后，检查 Wiki 层里涉及被移动文件的 `[[wikilink]]` 是否仍有效。

例外情况：
- 无匹配且需要新建子目录时，先与用户确认。

## 建页与格式

模板：
- Wiki 页面用 `templates/wiki.md`，用 `type` 区分概念页和矛盾页。
- 详细文档用 `templates/sources-reference.md`。
- Wiki 配套详文命名为 `<入口文档名>-references.md`，如 `ecc.md` → `ecc-references.md`。

原始资料：
- 保留原始语义名称。
- 按分类直接存入 `sources/<子目录>/`。
- Markdown 资料在开头添加 frontmatter。

frontmatter：所有页面的 frontmatter 必须完整填写。

链接规则：
- 每个 `[[wikilink]]` 必须指向真实存在的页面。
- 目标不存在时，不添加链接。

例外情况：
- 内容有独立、长期价值时，先建页再链接。

禁止：
- 为满足链接完整性创建空壳或无意义页面。

语法：
- 用 Obsidian 原生语法：wikilinks、frontmatter、callout、tags、脚注。
- 遵循 CommonMark。
- 不用 HTML 标签或自定义语法。

## 溯源与引用

每条 Wiki 必须填写 `source`，按真实资料来源选择：

| 资料来源 | `source` 值 | 引用要求 |
|----------|--------------|----------|
| 已有真实 Sources 文件 | `"[[sources/实际文件路径]]"` | 每个来自 Sources 的要点都用脚注引用文件及实际行号 |
| 库外原始资料 | URL | 脚注引用 URL，无需行号 |
| 无独立原始资料，如自身整理、用户原创沉淀或纯会话决策 | `self` | 不要求虚构行号，如需标注可引用正文自身说明 |

真实来源：
- 存在真实来源时，必须优先链接。
- 不能用 `self` 绕过溯源。

禁止：
- 捏造 Source。
- 创建空壳 Source。
- 为满足字段要求把 Wiki 正文复制到 `sources/`。

多个来源：
- 来自多个真实 Sources 时，`source` 填主 Source。
- 其余来源以正文脚注精确记录。

Sources 脚注：
- 正文用 `[^n]` 标注。
- 定义写在底部“引用索引”。
- 定义格式为 `[^n]: [[文件名]] L起始行-结束行 — 简要说明`。
- 行号写法如 `L42-58`。
- 读取原文时记录实际行号。
- 原资料变更后，重新校准引用这份资料的 Wiki 页的行号。

`source` 不得指向会被删除的临时 Agent memory 文件。

## 通用写入流程

对 `wiki/` 与 `sources/` 的创建和编辑均适用：

1. 写入前调用 `wiki_search`，检查已有知识与重复内容。
2. 决策有以下四种，优先 `UPDATE` / `NOOP`：
   - `ADD`：新建。
   - `UPDATE`：并入已有页。
   - `NOOP`：已有内容已覆盖，不写。
   - `CONTRADICT`：走矛盾页或向用户提出。
3. 使用文件工具，按本文件前文的规则写入。
4. 写入完成后，调用 `wiki_sync` 同步索引。
5. 检查查重报告，有意外重复就处理。

## 标准化处理

用户要求“标准化处理”时，对本次改动逐项检查并修复：

- 索引：改动的 Wiki 页在 `wiki/_index.md` 有一行。
- 断链：`[[wikilink]]` 和文中文件路径都指向存在的文件。
- 断链：删除或移动文件后，同时查其他文件里的旧路径。
- 格式：frontmatter、脚注、`source` 符合“建页与格式”和“溯源与引用”。
- 写法：符合「写作规范（简化技术英语）」小节。

## 记忆分工与提炼

留在 Agent 自带记忆 / 规则系统的内容：
- 瞬时偏好。
- 会话进度。
- 当前项目约定。

进入 `wiki/` 的内容：
- 长期技术知识。
- 需跨会话或跨 Agent 共享的决策。

进入 `sources/` 的内容：
- 详细原始资料。

**提炼仅由用户主动触发，不自动执行。**

操作步骤：
1. 用文件工具读取自己的记忆。
2. 逐篇调用 `wiki_check_scope`。
3. 已在 `sources/`、`wiki/`、`templates/` 范围内的，跳过提炼。
4. 其余逐篇查重、决策。
5. 写入和同步遵循“通用写入流程”。
6. 仅在提炼完成且 `wiki_sync` 成功后，按“清理边界”清理源内容。
7. 告知用户提炼结果。

清理边界：
- 只清理本次已成功沉淀的临时记忆条目。
- 共享文件仍含未提炼内容时，仅移除对应条目。
- 不得删除 `CLAUDE.md` / `AGENTS.md` 等项目规则文件。
- 不支持安全的条目级删除时，保留原文件。

临时记忆文件可整体删除的条件：
- 一次性。
- 独立。
- 已完整提炼。

整体删除按记忆系统自身的规则执行。

本文件和 `templates/project-rules.md` 的关系：
- 本文件是知识库的现行操作规范。
- [templates/project-rules.md](templates/project-rules.md) 是注入外部项目的接入说明。
- 两者有三类共同规则：写入约定、范围检查、清理边界。
- 涉及知识库的共同规则，以本文件为准。
- 改这三类规则时，同步检查 `templates/project-rules.md` 是否要更新。

## 工具入口

工具分工：
- 正文由 Agent 的文件工具读写。
- wiki-query 读取 Markdown 并维护派生的 SQLite 索引。
- 查重报告只提示相似文档，不自动合并。

检索：
- 知识检索用 `wiki_search`。
- `wiki-query` 仅索引 `wiki/` 与 `sources/`（跳过 `claude-code-system-prompts`）；查 `rules/`、`docs/`、`templates/`、`claude-code-system-prompts` 时，用 `rg` / glob。
- 查代码片段、具体文本、文件名模式时，用 `rg` / glob。
- 查非 Markdown 文件时，用 `rg` / glob。

运维：
- 构建、启动和 CLI 运维按需查阅 [wiki-query README](mcp/wiki-query/README.md)。

校验：
- 提交前钩子：`.githooks/pre-commit`（新克隆执行 `git config --local core.hooksPath .githooks` 启用）。
- 手动巡检：`python scripts/check_vault.py --all`（暂存区用 `--staged`）；实现见 [scripts/check_vault.py](scripts/check_vault.py)。

MEMORY.md：
- 根目录 [MEMORY.md](MEMORY.md) 是文件记忆入口。
- 服务通过 Junction/链接把本 vault 用作项目记忆时，遵守以下规则：
  - `MEMORY.md` 仅维护少量长期有效的偏好与知识指针。
  - 变更涉及入口或引用时，检查并更新 `MEMORY.md`。
  - 发现失效引用时，也检查并更新 `MEMORY.md`。
  - 知识库操作以本文件为准。
  - `MEMORY.md` 不替代外部项目自身的规则。

## Git 凭据与输出脱敏

凭据存放：
- 凭据只存系统安全凭据管理器（本机为 Git Credential Manager，`credential.helper=manager`）。
- remote URL 与 git 配置中不得出现明文 token。
- 禁用 `credential.helper store` 及任何明文转存。

注意：命令可能输出凭据时，输出必须先过脱敏管道。

具体规则：
- 可能输出凭据的情况：`git remote -v`、config 查看、认证报错。
- 正常输出和错误输出都适用。
- 脱敏后的输出才可进入工具输出或日志。

脱敏管道示例：

```bash
sed -E 's/(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]+/\1_[REDACTED]/g; s#(https?://)[^/@[:space:]]+@#\1[REDACTED]@#g'
```

脱敏的参考资料：
- 迁移与验收步骤见 [sources/security/feedback_git-token-security.md](sources/security/feedback_git-token-security.md)。
- 检查入口为 `/vault/scripts/git-token-check.sh [仓库路径]`（脱敏输出，正常与错误输出均已覆盖）。
