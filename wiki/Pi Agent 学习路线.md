---
name: Pi Agent 学习路线
description: earendil-works/pi（TypeScript Monorepo）的零基础四步源码学习路线与核心架构拆解 — 入门 Coding Agent 框架时参考
type: learning-roadmap
updated: 2026-12-08
tags: [agent, pi-agent, coding-agent, typescript, learning-roadmap, tui]
source: "https://github.com/earendil-works/pi"
---

# Pi Agent 学习路线

```text
Pi Agent
├── 0. 仓库根配置（整个“大工坊”的总目录）
│   ├── package.json                                  # 声明这是一个 Monorepo（大仓库套多个独立小包），管理全局构建脚本
│   ├── README.md                                     # 官方入口：安装方式、核心定位、安全隔离说明
│   └── scripts/                                      # 构建打包与发版前检查脚本（小白可先忽略）
│
├── 1. packages/ —— 【核心 4 大件：小白必学，决定 Pi 90% 的本质】
│   │
│   ├── ai/  (@earendil-works/pi-ai)                  # 【嘴巴与翻译官】统一接管 30+ 家大模型，抹平各家接口差异
│   │   ├── src/types.ts                              # 定义统一“语言规范”：所有模型对话只认 user / assistant / toolResult
│   │   ├── src/api/                                  # 各厂商底层“驱动程序”（OpenAI、Anthropic、Gemini、Bedrock 等原生协议）
│   │   ├── src/auth/                                 # “门禁钥匙管家”：管理 API Key、环境变量回退、OAuth 登录与并发安全的 Token 刷新
│   │   ├── src/providers/                            # 厂商组装工厂：把“模型清单 + 认证方式 + 底层驱动”打包成一个供应商对象
│   │   ├── src/models.ts & models.generated.ts       # 模型总目录与统一调用入口（提供 stream 流式 / complete 完整 / streamSimple 简化调用）
│   │   └── src/utils/                                # 零碎工具箱：流式增量 JSON 解析、Token 估算、费用计算
│   │
│   ├── agent/  (@earendil-works/pi-agent-core)       # 【心脏与发动机】负责让 AI “思考 → 调工具 → 看结果 → 再思考”自主循环
│   │   ├── src/types.ts                              # 核心契约：定义上下文(AgentContext)、工具执行模式(并行/串行)、前后拦截钩子
│   │   ├── src/agent-loop.ts                         # ★全库最核心文件★ 双层死循环引擎：
│   │   │                                             #   ├─ 外层循环：干完活后检查有没有追加任务（Follow-up）
│   │   │                                             #   ├─ 内层循环：调模型 → 跑工具 → 检查用户有没有中途插话（Steering）
│   │   │                                             #   └─ 最晚转换：临发给大模型前一刻，才做上下文裁剪(transformContext)与格式清洗(convertToLlm)
│   │   └── src/agent.ts                              # 对外遥控器（Agent 类）：封装状态、消息队列，提供 prompt / steer / followUp / abort / continue
│   │
│   ├── tui/  (@earendil-works/pi-tui)                # 【脸面与显示器】终端命令行界面引擎（与 AI 逻辑彻底解耦）
│   │   └── src/tui.ts & src/index.ts                 # 差量渲染（Differential Rendering）：屏幕上只重绘变化的那几行，打字机流式输出不闪烁
│   │
│   └── coding-agent/  (@earendil-works/pi-coding-agent)  # 【完整成品：编程助手 CLI】把上面 3 个包拼装成你能直接敲命令用的 `pi`
│       ├── src/main.ts                               # 程序大门：支持交互式终端(TUI)、纯输出/JSON 自动化、RPC 远程控制、SDK 嵌入 4 种模式
│       ├── src/core/
│       │   ├── system-prompt.ts                      # “岗位说明书”：拼装系统提示词，挂载默认 4 大工具（read 读、write 写、edit 改、bash 跑命令）
│       │   ├── agent-session.ts                      # “存档管理器”：把对话存成一棵树（任意节点可分叉试错），管理上下文压缩与会话恢复
│       │   ├── skills.ts                             # “外挂技能书”：按需加载外部 Skills 指令包
│       │   ├── slash-commands.ts                     # “快捷键注册表”：管理 /login、/reload 等斜杠命令
│       │   └── prompt-templates.ts                   # “常用话术模板”：读取 .md 模板文件，支持 $1、$2 等命令行式参数替换
│       ├── src/modes/interactive/interactive-mode.ts # 交互界面的总调度员：连接键盘输入、斜杠命令与 TUI 渲染
│       └── docs/                                     # 必读官方手册（packages.md 扩展打包、rpc.md 远程协议、containerization.md 沙箱隔离等）
│
├── 2. packages/ —— 【进阶支撑包：做企业级/持久化/远程化时再学】
│   ├── schema/     (@earendil-works/pi-schema)       # 【质检员】数据结构校验（pi-agent-core 的底层依赖）
│   ├── telemetry/  (@earendil-works/pi-telemetry)    # 【黑匣子】可观测性埋点契约（Span/指标），可对接 OpenTelemetry 或 Sentry
│   ├── durable/    (@earendil-works/pi-durable)      # 【防断电存档】持久化对话、任务与文档运行时，支持断线/崩溃后恢复
│   ├── env/        (@earendil-works/pi-env)          # 【工作场地抽象】本地与远程执行环境管理
│   ├── mcp/        (@earendil-works/pi-mcp)          # 【万能插座】接入 MCP（Model Context Protocol）生态外部工具
│   ├── codemode/   (@earendil-works/pi-codemode)     # 【代码执行辅助】代码模式相关支撑能力
│   └── chord/      (@earendil-works/chord)           # 【跨进程总线】供上层多端应用共享的对象运行时（存储、文档、热重载插件、HTTP/Worker）
│
└── 3. apps/ —— 【上层演示与衍生应用：零基础直接跳过】
    ├── p2/                                           # 组合 chord + ai/durable/env/mcp/tui 等库构建的完整应用
    └── p3/                                           # 基于 chord + schema + telemetry 构建的衍生服务应用
```

该树状图对应 GitHub 官方主仓库 [github.com/earendil-works/pi](https://github.com/earendil-works/pi)（TypeScript Monorepo，MIT 协议，历史上由 `badlogic/pi-mono` 演进而来）。[^1]

---

## 一、零基础先建立 3 个底层认知（避免一头扎进代码迷路）

### 1. 严格的单向依赖链（谁依赖谁）

Pi 的目录看似很多，但核心包的依赖方向绝对单向，**下层不知道上层的存在**：

| 层级 | 对应包 | 依赖关系 | 小白理解 |
| --- | --- | --- | --- |
| **第 1 层（底座）** | `pi-ai`、`pi-tui`、`pi-schema`、`pi-telemetry` | 互不依赖 | 拆出来都能当独立工具库用 |
| **第 2 层（引擎）** | `pi-agent-core` | 依赖 `pi-ai`、`pi-schema`、`pi-telemetry` | 只管循环跑任务，不管长什么界面、也不管是不是写代码 |
| **第 3 层（成品）** | `pi-coding-agent` | 组装以上全部 + `pi-mcp`、`pi-codemode` 等 | 给引擎装上“读写代码工具 + 黑框界面”，变成编程助手 |

### 2. Pi 最反直觉的设计取舍（也是新手最容易踩的坑）

* **极简工具集**：默认只给大模型 4 个工具——`read`（读文件）、`write`（写文件）、`edit`（改文件）、`bash`（跑终端命令）。官方**刻意不内置**“多代理协作（Sub-agents）”和“规划模式（Plan Mode）”，主张按需通过插件包（Extensions / Skills）扩展，或直接让 Pi 自己写一个。
* **零内置权限拦截（高危注意）**：Pi 默认**没有**“弹窗问你是否允许删除文件”的权限系统，它直接继承你启动终端时的操作系统权限。跑不可信任务时，必须用官方文档 `packages/coding-agent/docs/containerization.md` 中的 Docker、Micro-VM（Gondolin）或 OpenShell 沙箱隔离。

### 3. 看懂 `agent-loop.ts` 里的 3 个核心机制，就懂了现代 Agent 骨架

1. **双层循环 + 插话机制（Steering vs Follow-up）**：普通脚本跑起来就不能停；Pi 在内层循环跑完当前这批工具后，立刻检查用户有没有中途“插话（Steering）”，有就立刻塞进上下文纠正方向；只有当 AI 觉得活干完了，外层循环才检查有没有“后续追加任务（Follow-up）”。
2. **并行干活，按序交卷**：大模型一次要求调用 3 个工具时，默认并发执行以提高速度（只要其中有 1 个标记为 `sequential` 则整批降级为串行），但写回给大模型看的结果，严格按模型当初请求的顺序排列，防止模型逻辑错乱。
3. **树状会话（Session Tree）**：普通聊天记录是直线，改错了只能重来；Pi 把会话存成树，你可以回到第 3 轮分叉出“方案 A”和“方案 B”，分叉前共享历史，分叉后互不干扰。

---

## 二、零基础 4 步实操学习路线（精确到文件）

不要从头到尾通读全仓库（包含 2000+ 页面级文档与多语言配套文件，直接看必弃坑），严格按以下顺序逐层啃：

1. **先跑通体感（30 分钟）**
   * 确保本地安装 **Node.js 22.19+**，全局安装 CLI：`npm install -g --ignore-scripts @earendil-works/pi-coding-agent`。
   * 在空测试文件夹下执行 `pi`，输入 `/login` 接入任意 API Key，让它创建并修改一个测试文件，直观感受流式输出与工具调用过程。

2. **只读模型调用层（1~2 小时）**
   * 打开 `packages/ai/src/types.ts`，看懂一次对话的 `Context` 和 `Message` 长什么样。
   * 打开 `packages/ai/src/models.ts`，再任选 `packages/ai/src/api/` 里一个你熟悉的协议文件（如 `openai-completions` 或 `anthropic-messages`），看清“你的文字怎么变成 HTTP 流式请求”。

3. **精读核心循环引擎（半天，全库含金量最高）**
   * 依次阅读：`packages/agent/src/types.ts` → `packages/agent/src/agent-loop.ts` → `packages/agent/src/agent.ts`。
   * 读完后拿纸画出：`用户发消息 → convertToLlm → 调模型 → 判 stopReason → 执行工具 → 查 Steering → 查 Follow-up` 的闭环图。

4. **看懂如何组装成实用产品（1 天）**
   * 顺着入口 `packages/coding-agent/src/main.ts` 往下摸，重点只看 3 个文件：
   * `src/core/system-prompt.ts`（看它怎么用极简提示词教模型用那 4 个工具）
   * `src/core/agent-session.ts`（看树状会话怎么存和切）
   * `src/core/slash-commands.ts`（看 `/命令` 怎么路由）

其余 `packages/tui`（终端绘制）、`packages/durable`（持久化）、`packages/chord` 与 `apps/` 属于工程进阶模块，在你自己动手复刻出一个极简版 Agent 之前，**完全不需要碰**。

---

## 事实核查与置信度标注

* **核心 4 包结构、关键文件路径、`agent-loop` 机制、内置工具与安全特性**：**高**（已核查 [github.com/earendil-works/pi](https://github.com/earendil-works/pi) 源码路径、官方 README 及 2026 年 11 月末索引的 DeepWiki/Repowise 架构记录）。
* **外围支撑包与衍生应用（`packages/durable`、`env`、`mcp`、`codemode`、`chord`、`apps/p2`、`apps/p3`）内部细粒度文件**：**中**（顶层包名与职责已从仓库依赖表与文档核实，但该仓库迭代极快，个别非核心子包或早期社区文章中提及的 `protocol`/`client`/`server`/`session-backends` 在最新提交中可能存在合并或目录重构，具体到内部子文件需以 `git clone` 后的最新 `main` 分支为准）。

## 相关概念

- [[wiki/Agent核心循环|Agent 核心循环：上下文组装与工具执行]] — 理解通用 Agent 主循环与工具执行流程
- [[wiki/Agent驱动Rust学习|Agent驱动Rust学习：以Codex为地图构建Coding Agent Runtime能力]] — 同类以开源 Coding Agent 仓库为地图的学习路线
- [[wiki/Agent Skills|Agent Skills：按任务加载操作说明]] — 对应 Pi `coding-agent` 的按需加载 Skills 机制

## 引用索引

[^1]: https://github.com/earendil-works/pi — Pi Agent 官方仓库源码与 README 文档
