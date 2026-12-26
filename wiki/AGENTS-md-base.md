---
name: AGENTS-md
description: 全局行为准则与项目开发规范的双层 AGENTS.md 模板；默认使用 Codex 目录，兼容 Claude Code、ZCode、MiMo Code 等 Agent 的规则入口
type: concept
updated: 2026-12-27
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

---
````

---

# 第二层：项目级 AGENTS.md

> 文件位置：`./AGENTS.md`（项目根目录，项目特有）

项目层放**开发规范 + 项目配置**。每个项目独立定制。

```markdown
# AGENTS.md — 项目规则

## 1. 通用底线

- 对话风格：默认用 ELI5 的方式和我说话（通俗好懂但不幼稚，关键术语保留在括号里），如果我要求则深入讲解。仅在解释概念和原理时使用该风格；翻译、写代码、改写、计算等任务直接给出准确结果。
- 按任务分流：简单问答、一次性脚本和纯文档微调直接执行，不启动重流程；多步骤研发或长期维护项目读取 `rules/开发流程.md`。
- 先重述目标：接到任务后，用自己的话重述用户的目标和要解决的问题，再动手。
- 写计划前对齐：错了要返工的先对齐，错了好改的自己定。写计划前用大白话重述改动范围、完成标准和下一步动作，用户确认后再写计划；视觉或文风任务先出极小样片。
- 经验沉淀：仅由用户主动触发（或用 `/learn`），不自动执行；不得修改「工作区实况与坑点」之前的各节（分级细则见第 3 节）。
- 硬指标门禁：断链、格式红线与静态检查，先跑脚本或测试过门禁；语义和审美问题交独立子代理或用户判断。
- 对外操作审批：执行 `git push`、部署、开 PR 或改外部共享文档前，先本地起草并展示 `diff` 或命令，获批后再执行。
- 一手来源核实：结论、数值、引文、路径和命令结果，对照原文或实测输出，不凭记忆猜测。
- 不懂先查：遇到不懂的概念、报错或领域知识，先网络搜索和调研，再作答。
- 不明先问：需求不明确时，用提问工具向用户澄清，不擅自猜。
- 日志落盘：设计依据和长命令日志写入任务目录或临时文件，上下文只保留摘要、路径和退出码。

## 2. 上下文交接

- 阶段切换交接：大任务阶段切换（规划定稿、首步验收或编码完成）时，提醒用户写交接文件并开新会话；文件写明目标、决策和文件路径，不依赖中途压缩。

## 3. 按需加载索引（仅在匹配任务时读取）

| 规则或技能 | 何时读取 | 位置 |
|---|---|---|
| 开发流程 | 实施多步骤功能、双阶段交付、编写脚本/CLI 或后台长任务时 | `rules/开发流程.md` |
| 计划前调研 | 复杂、多领域、陌生任务，或对比近 30 天社区方案时 | `rules/计划前调研.md` |
| 场景验证矩阵 | 执行非简单脚本的测试与视觉验收时 | `rules/验证矩阵.md` |
| 代码审查细则 | 做独立代码审查前 | `rules/REVIEW.md` |
| 经验沉淀 | 用户主动触发经验沉淀（或 `/learn`）时 | `rules/经验沉淀.md` |
| 视频制作规范 | 制作 AI 漫剧、写分镜提示词、调用生图或视频插件、出对话镜、统一角色声音、去水印、交片时 | `rules/视频制作.md` |
| 网文写作规范 | 写或改小说正文时 | `rules/网文写作规范.md` |
| 纠正驱动学习 | 用户要求教他、带他练习一项技能时 | `rules/纠正驱动学习.md` |
| 快变工具与 API | 使用变化快的 CLI、SDK 或内部 API 时，先查最新技能或文档，不猜参数 | `.agents/skills/` 或全局技能目录 |
| 外部知识库 | 存取个人长期知识或查看技能源码时（写入前必须由用户确认） | 宿主机 `D:\Files\Obsidian\` 与 `MrSong9957/Obsidian` |

## 4. 写作规范（简化技术英语，ASD-STE100 中文版）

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

## 5. 工作区实况与坑点（按项目更新）

仅在用户主动触发沉淀时，按 `rules/经验沉淀.md` 追加本项目专属避坑项。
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
