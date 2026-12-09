---
name: AGENTS-md
description: 全局行为准则与项目开发规范的双层 AGENTS.md 模板；默认使用 Codex 目录，兼容 Claude Code、ZCode、MiMo Code 等 Agent 的规则入口
type: concept
updated: 2026-12-09
tags: [agent, agents-md, claude-md, template, karpathy, setup]
source: https://learn.chatgpt.com/docs/agent-configuration/agents-md
---

# AGENTS.md 双层架构模板

> 来源：
> - 全局层：[andrej-karpathy-skills](https://github.com/forrestchang/andrej-karpathy-skills) — Karpathy 四条行为准则
> - 项目层：自建

规则正文统一保存在 `AGENTS.md`。Codex、ZCode、MiMo Code 等 Agent 工具原生支持该文件；`CLAUDE.md` 仅用于适配 Claude Code 的加载机制，不维护另一套规则正文。[^codex][^zcode][^mimo]

`CLAUDE.md` 的全部内容只有一行：[^claude]

```markdown
@AGENTS.md
```

全局的 `~/.claude/CLAUDE.md` 导入同目录的 `~/.claude/AGENTS.md`，项目级的 `./CLAUDE.md` 导入同目录的 `./AGENTS.md`。相对导入路径以所在的 `CLAUDE.md` 为基准；调查与文档依据见 [[wiki/agents-md-claude-md|AGENTS.md 与 CLAUDE.md 配置关系]]。[^claude]

---

# 第一层：全局 AGENTS.md

> 默认示例位置：`~/.codex/AGENTS.md`（Codex 用户级，跨项目生效）。设置了 `CODEX_HOME` 时使用其目录内的 `AGENTS.md`。[^codex]

全局层放**行为准则 + 个人偏好**，不放项目特定配置。下方 Karpathy 四条准则供各 Agent 复用；项目层为自建规范。[^karpathy]

### 不同 Agent 的全局规则入口

| Agent 工具 | 规则正文位置 | 加载方式 |
|---|---|---|
| Codex（默认） | `~/.codex/AGENTS.md`，或 `$CODEX_HOME/AGENTS.md` | 原生读取；同目录非空 `AGENTS.override.md` 优先于 `AGENTS.md`。[^codex] |
| Claude Code | `~/.claude/AGENTS.md` | 适配文件 `~/.claude/CLAUDE.md` 仅含一行 `@AGENTS.md`。[^claude] |
| ZCode | `~/.zcode/AGENTS.md` | 原生读取用户全局与当前 Workspace 的 `AGENTS.md`；不展开 `@import` / `@include`。[^zcode] |
| MiMo Code | `<实际全局配置目录>/AGENTS.md`；Linux 通常为 `~/.config/mimocode/AGENTS.md` | 原生读取；也可在用户配置的 `instructions` 数组中显式指定共享规则文件的绝对路径。[^mimo] |

`~` 表示运行该 Agent 的用户主目录。规则目录与程序安装目录是两回事；其他支持 `AGENTS.md` 的工具，按其实际用户配置目录放置相同规则正文。

MiMo Code 的 Windows / XDG 路径应以当前版本实际解析的配置目录为准；设置 `MIMOCODE_HOME` 时使用 `<MIMOCODE_HOME>/config/AGENTS.md`，设置 `MIMOCODE_CONFIG_DIR` 时优先检查该目录下的 `AGENTS.md`。不要把项目级 `.mimocode/` 当成用户全局目录。[^mimo]

同时使用多个工具时，将下方 `AGENTS.md` 正文放入各工具的原生入口，或使用其明确支持的共享文件配置。`CLAUDE.md` 的单行适配仅用于 Claude Code。[^claude][^zcode][^mimo]

### 全局规则正文

````markdown
# AGENTS.md

## Karpathy 编码准则
减少编码常见错误。和项目指令配合使用。准则偏向谨慎。小型任务可以简化流程。

## 1. 编码前思考
不擅自猜测。写明疑问与方案取舍。

- 修改前，阅读相关实现和测试代码。
- 写明你的前提假设。存在疑问时，先提问，再实现。
- 需求有多种解读时，列出差异。不私自选定方案。
- 存在更简单方案时，主动说明。必要时指出方案缺陷。
- 内容存在歧义时，停止工作。指明疑点，发起提问。

## 2. 极简主义
使用最少代码解决问题。不预判未来需求。

- 不增加需求以外的功能、扩展能力、配置项。
- 仅单次使用的代码，不封装通用接口或框架。
- 不为不可能发生的错误编写处理逻辑。
- 用50行可以完成，不写200行。

自检：资深工程师判定代码过于复杂 → 简化代码。

## 3. 精准修改
仅修改任务需要的内容。仅清理本次改动引入的冗余。

- 先查看未提交改动。不覆盖、不回滚用户或其他代理的工作。
- 不顺手修改无关代码、注释、格式。不重构无故障代码。
- 遵循项目现有的编码风格。
- 删除本次改动后不再使用的导入、变量、函数。
- 发现原有无关废弃代码，仅告知，不删除。

校验：每一处修改，都可以关联到当前任务。

## 4. 目标驱动执行
定义成功标准。持续验证，直到达标。

- 添加校验：编写非法输入测试用例，再使测试通过。
- 修复缺陷：编写复现缺陷的测试用例，再使测试通过。
- 重构代码：保证重构前后，测试全部通过。

多步骤任务，先输出简短计划：
```
1. [步骤] → 验证：[检查点]
2. [步骤] → 验证：[检查点]
3. [步骤] → 验证：[检查点]
```
同一方案多次失败时，先收集证据、定位原因，再继续修改。
完成条件必须具体。不使用“让它工作”这类模糊描述。

准则生效标志：无效改动变少；过度实现引发的返工变少；疑问在编码前提出，不在出错之后提出。

````

---

# 第二层：项目级 AGENTS.md

> 文件位置：`./AGENTS.md`（项目根目录，项目特有）

项目层放**开发规范 + 项目配置**。每个项目独立定制。

```markdown
# AGENTS.md — 项目规则

## 1. 通用底线与写作标准

- 按任务分流：简单问答、一次性脚本和纯文档微调直接执行，不启动双阶段重流程。多步骤研发或长期维护项目才按需读取开发流程。
- 写计划前对齐：错了要返工的先对齐，错了好改的自己定。写计划前，必须先用自己的大白话重述最关键的 20%。这 20% 包括用户的目标、要解决的问题、动哪些内容、怎么算做完，以及 Agent 接下来要做什么。用户认了，再写计划。剩下的 80% 由 Agent 自己定，写进计划。关键 20% 有缺失或歧义时，启动 `ce-brainstorm` 并搭配询问工具（如 `ask_question`）提问，不得脑补。面对视觉或文风任务，先出极小样片让用户校准，再批量执行。
- 陌生领域查资料：遇到第 3 节表外任务时，先查本地库和官方文档，再搜社区方案。外部参考必须先小步试跑验证，不得全量套用。
- 经验沉淀分工：临时进度和零散偏好留工作区记忆。经验沉淀仅由用户主动触发（或用 `/learn`），不自动执行。简短避坑项（1–2 句）只允许追加进第 4 节（超 10 条拆出），不得修改前三节。长规范或模板进 `docs/references/` 并挂第 3 节索引，跨项目知识进 `/vault`。
- 硬指标脚本门禁：断链、格式红线与静态检查，必须先跑 `python3 scripts/check_workspace.py` 或项目测试过门禁。语义和审美问题交给独立子代理或用户判断。
- 最小实现：只做当前明确要求的功能，不预先搭建通用框架或未来兼容。
- 对外操作审批：执行 `git push`、部署、开 PR 或改外部共享文档前，先本地起草。向用户展示 `diff` 或命令，获批后再执行。
- 一手来源核实：结论、数值、引文、路径和命令结果，必须对照原文或实测输出。不得凭记忆猜测。
- 长任务监控：耗时长的评测、构建或后台任务，使用监控定时器汇报进度，不盲目等待。
- 写作规范：全部中文输出与文档按 `rules/简化技术规范.md` 执行。解释代码或概念时：
  - 首句先用 1 句大白话点破核心意图或判断口诀（例如「有 `self` 用 `.`，没 `self` 用 `::`」），不得先铺垫背景。
  - 日常问答控制在 3–5 句话内；不得逐行流水账，不得先讲术语百科再给结论。
  - 只补当前片段里首次出现的陌生函数、符号或反直觉点（如 `f64::powi`、隐藏行 `#`）；已知基础语法不展开。
  - 对照示例：❌ 先定义「接收者」「所有权」「命名空间」再按行拆解；✅ 「`self` 借用点号前的 `p1`，`other` 借用括号里的 `p2`，合起来算两点距离。只有点号前的 `p1` 自动补 `&`，`&p2` 必须手写。」
- 接口自解释与日志落盘：仓内脚本和 CLI 用严格参数和直接报错引导调用。设计依据和长命令日志写入 `docs/logs/` 或临时文件，上下文只保留摘要、路径和退出码。

## 2. 上下文生命周期（交接与分叉）

- 阶段切换交接：规划定稿、第一步验收或编码完成后，写交接文件并开新会话。文件写明目标、决策和文件路径，不依赖中途压缩。
- 并行支线分叉：会话中途出现独立任务时，立刻分叉（`fork`）会话并行推进。
- 压缩兜底（自建循环）：仅在上下文接近 500k token 时触发自动压缩。压缩摘要必须固定保留当前活跃文件路径和已验证决策。

## 3. 按需加载索引（仅在匹配任务时读取）

| 规则或技能 | 何时读取 | 位置 |
|---|---|---|
| 开发流程 | 实施多步骤功能或双阶段交付时 | `rules/开发流程.md` |
| 计划前调研 | 复杂或多领域任务、对比近 30 天社区方案时 | `rules/计划前调研.md` |
| 场景验证矩阵 | 执行非简单脚本的测试与视觉验收时 | `rules/验证矩阵.md` |
| 代码审查细则 | 执行独立审查（`ce-code-review`）前 | `rules/REVIEW.md` |
| 视频制作规范 | 制作 AI 漫剧、写分镜提示词时 | `rules/视频制作.md` |
| Seedance 使用规则 | 出对话镜、统一角色声音、去水印时 | `rules/Seedance使用规则.md` |
| 网文写作规范 | 写或改小说正文时 | `rules/网文写作规范.md` |
| 纠正驱动学习 | 用户要求教他、带他练习一项技能时 | `rules/纠正驱动学习.md` |
| 快变工具与 API | 使用变化快的 CLI、SDK 或内部 API 时，先查最新技能或文档，不猜参数 | `skills/` 或全局技能目录 / `context7` / `gemini-api-docs` |
| 外部知识库 | 存取个人长期知识或查看技能源码时（写入前必须由用户确认） | 宿主机 `E:\Files\Obsidian\`（容器 `/vault`）与 `MrSong9957/Obsidian` |

## 4. 工作区实况与坑点（按项目更新）

仅在用户主动触发沉淀时，追加本项目专属的简短避坑项；超过 10 条拆入 `docs/references/`。
```

## 相关概念

- [[wiki/agents-md-claude-md|AGENTS.md 与 CLAUDE.md 配置关系]] — Claude Code 单行适配的文档依据与加载机制
- [[wiki/Agent工具初始化配置|Agent 工具初始化配置]] — 引用本模板的五步初始化清单，本模板为其第 2 步
- [[wiki/ce + last30days 技能组合|ce + last30days 技能组合]] — 同一初始化流程第 3 步安装的技能组合

## 引用索引

[^codex]: https://learn.chatgpt.com/docs/agent-configuration/agents-md — Codex 的全局目录、`CODEX_HOME` 与覆盖文件优先级。
[^claude]: https://code.claude.com/docs/zh-CN/memory — Claude Code 用户指令位置与相对导入路径解析。
[^zcode]: https://zcode.z.ai/cn/docs/agents#项目指令文件 — ZCode 的用户全局 / Workspace 指令路径与导入限制。
[^mimo]: https://github.com/XiaomiMiMo/MiMo-Code/blob/main/packages/cli/src/session/instruction.ts — `globalFiles()` 与 `instructions` 文件加载；https://github.com/XiaomiMiMo/MiMo-Code/blob/main/packages/shared/src/global.ts — XDG 与 `MIMOCODE_HOME/config` 路径解析；https://github.com/XiaomiMiMo/MiMo-Code#configuration — 各平台配置目录。
[^karpathy]: https://github.com/multica-ai/andrej-karpathy-skills — 全局正文所依据的四条编码准则。
