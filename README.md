# Obsidian 知识库

> 本文档是知识库的**导航索引**。检索优先使用 wiki MCP（`wiki_search`）；无 MCP 时在此按领域浏览查找。根目录 [MEMORY.md](MEMORY.md) 是文件记忆入口，仅服务 Junction/链接方式使用本 vault 的外部项目会话。

## 仓库概览

```
obsidian/
├── CLAUDE.md / AGENTS.md            # Schema 层（LLM 行为规则 + 分类规则）
├── MEMORY.md                        # 文件记忆入口（少量偏好与知识指针）
├── README.md                        # 知识库导航索引
├── wiki/                            # Wiki 层（按领域组织）
├── sources/                         # 原始资料层（按子目录分类）
│   ├── agent/                       # Agent 架构、多代理系统
│   ├── claude-code/                 # Claude Code 配置、CLI、MCP
│   ├── dev/                         # 编程语言、开发实践
│   ├── learning/                    # 学习方法论、思维模型
│   ├── projects/                    # 项目规划、进度记录
│   ├── security/                    # 安全实践、密钥管理
│   └── tools/                       # CLI 工具、编辑器配置
├── docs/                            # 修复日志与验收材料（docs/logs/）
├── mcp/                             # wiki-query MCP server（Rust）
├── rules/                           # 项目规则复制源（初始化时复制到目标项目）
├── scripts/                         # 运维脚本（check_vault.py、regenerate_index.py、git-token-check.sh）
├── .githooks/                       # Git 钩子（pre-commit）
├── .agents/                         # 技能定义（.agents/skills/，20 个）
└── templates/                       # 页面模板（4 个）
```

---

## Wiki 导航

### Claude Code

| 文档 | 说明 |
|------|------|
| [[wiki/claude-code.md\|配置与工作流]] | settings.json、CLAUDE.md、rules、记忆系统、插件、Hooks、子代理、MCP |
| [[wiki/Claude-Code-Statusline-部署与故障恢复\|Statusline 部署与故障恢复]] | 状态栏运维手册——部署结构、容器实测流程、边界验证与排障 |
| [[wiki/AGENTS-md-base.md\|AGENTS.md 模板]] | 双层架构模板（全局 + 项目级） |
| [[wiki/agents-md-claude-md.md\|AGENTS.md 与 CLAUDE.md 配置关系]] | 四层级放置规则、AGENTS.md 默认替补逻辑、四档配置、import 共存方案 |

### 开发实践

| 文档 | 说明 |
|------|------|
| [[wiki/dev-practice.md\|开发实践]] | TDD、代码质量、调试、提示词技巧、KV 缓存 |
| [[wiki/frontend.md\|前端与 UI]] | UI 设计、终端 UI 测试、Playwright、技术栈策略 |
| [[wiki/dev-practice.md\|Git 安全]] | 认证安全、token 管理、credential 配置 |

### 架构与学习

| 文档 | 说明 |
|------|------|
| [[wiki/agent-arch.md\|Agent 架构]] | Agent 循环、多智能体、Harness 工程方法论 |
| [[wiki/learn-shareai.md\|Learn ShareAI]] | s01-s19 从零构建 Agent 学习笔记 |
| [[wiki/规格文档.md\|规格文档]] | 学习编程主方法——每个功能一份规格提示词，预测→实测验收，规格是母版、代码随用随生成 |
| [[wiki/mental-models.md\|思维模型]] | 跨学科思维模型（芒格 100 模型） |

### 工具指南

| 文档 | 说明 |
|------|------|
| [[wiki/cli-tools-productivity.md\|CLI 工具]] | 10 个提升生产力的 CLI 工具推荐 |
| [[wiki/container-python-setup.md\|容器 Python]] | 容器网络受限环境安装 Python |
| [[wiki/obsidian.md\|Obsidian]] | Obsidian CLI、知识仓库管理 |
| [[wiki/yazi.md\|Yazi]] | 文件管理器配置、主题、配色 |
| [[wiki/zhipu-mcp.md\|智谱 MCP]] | MCP 服务器配置、Web 抓取问题排查 |
| [[wiki/wiki-query-deploy.md\|wiki-query MCP 部署]] | wiki-query MCP 安装/配置/跨平台分发（GitHub Actions）与踩坑 |

---

## 原始资料（sources/）

按子目录分类组织，详见 [[sources/_index.md|原始资料索引]]。

| 子目录 | 用途 | 代表资料 |
|--------|------|----------|
| `agent/` | Agent 架构、多代理系统 | agent-arch-p1/p2、learn-shareai、openai-harness |
| `claude-code/` | Claude Code 配置、CLI、MCP | claude-code-p1、ecc、zhipu-mcp、stop-hook-design |
| `DeepSeek-Harness/` | DeepSeek Harness、AI IDE 设计资料 | deepseek-harness-context-essentials、ai-ide、vs-code-插件 |
| `dev/` | 编程语言、开发实践 | dev-practice、frontend、rust |
| `learning/` | 学习方法论、思维模型 | charlie-munger-mental-models、learning |
| `projects/` | 项目规划、进度记录 | email-assistant-journey、project-roadmap、publish-plan、mimocode-reading-guide、wiki-query-deploy-references |
| `security/` | 安全实践、密钥管理 | feedback_git-token-security |
| `tools/` | CLI 工具、编辑器配置 | obsidian、opencode、yazi-*、token-management |

---

## 技能（.agents/skills/）

每个技能一个文件夹，入口是 `.agents/skills/<技能名>/SKILL.md`。点开头的目录 Obsidian 不显示，用文件管理器或编辑器打开。

| 技能 | 用途 |
|------|------|
| agent-builder | 构建 AI Agent |
| auto-optimize | 自动优化技能 |
| comprehensive-testing | 系统性回归强化测试 |
| playwright-cli | 浏览器自动化测试 |
| skill-creator | 创建与优化技能 |
| ste-zh | 按 ASD-STE100 原则用中文汇报，只在明确激活时用 |
| ub-mode | 写和改代码时遵循精简原则，用 `/ub-mode` 调用 |
| byted-ark-seedance-pe | 分析和优化 Seedance 原始提示词 |
| byted-sol-seedance-prompt | 写 Seedance 2.0 视频提示词 |
| character-acting | 写实人物表演的逐镜指导和提示词 |
| kungfu-fight-prompt | 一对二功夫打斗提示词 |
| novel-to-script | 小说改编成剧本 |
| opening-retention | 短剧和漫剧的开场、冲突和集尾钩子 |
| particle-effects | 粒子特效的设计和描写 |
| safety-copyright-check | 媒体生成的安全和版权被拦时的诊断 |
| scene-multi-angle | 场景的补充机位 |
| text-to-image-prompt | 文生图提示词组装与生成（默认 16:9，先问需求并审核确认后再生成） |
| video-router | 视频制作技能总入口：端到端成片工作流与单项任务路由 |
| video-prompt-review | 独立审核视频生成提示词（只审不改），含通则与专项审核、汇总仲裁 |
| xuanhuan-fight-scene | 玄幻漫剧武打片段 |

---

## 管理方法

### 三层架构

1. **原始资料层** (`sources/`) — 外部仓库、原始材料，可读写，禁止删除
2. **Wiki 层** (`wiki/`) — 结构化知识，LLM 可读写
3. **Schema 层** (`CLAUDE.md` / `AGENTS.md`) — LLM 行为规则

### 检索方式

1. **wiki MCP**（可用时）— `wiki_search` 全文检索 wiki/ 与 sources/
2. **README.md** — 无 MCP 时按领域导航定位 wiki/ 文件
3. **文件搜索** — 必要时 rg / glob 兜底

根目录 [MEMORY.md](MEMORY.md) 是**文件记忆入口**：仅服务通过 Junction/链接把本 vault 用作项目记忆的场景，维护少量长期有效的偏好与知识指针，不承担全库检索。

### 提交前校验（pre-commit）

新克隆本仓库后，执行一次以下命令启用 `.githooks/pre-commit`：

```bash
git config --local core.hooksPath .githooks
```

- 自动校验：`git commit` 时运行 `python scripts/check_vault.py --staged`（检查暂存区）。
- 全库巡检：`python scripts/check_vault.py --all`。
- 回归测试：`python -m unittest scripts/test_check_vault.py -v`。

详见 [[sources/projects/LLM-WIKI-ARCHITECTURE.md|架构决策记录]]
