# Obsidian 知识库

> 本文档是知识库的**导航索引**。检索优先使用 wiki MCP（`wiki_search`）；无 MCP 时在此按领域浏览查找。

## 仓库概览

```
obsidian/
├── CLAUDE.md / AGENTS.md            # Schema 层（LLM 行为规则 + 分类规则）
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
├── scripts/                         # 运维脚本（check_vault.py、regenerate_index.py、git-token-check.sh）
├── .githooks/                       # Git 钩子（pre-commit）
├── .agents/                         # 技能定义（.agents/skills/，2 个）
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
| skill-creator | 创建与优化技能 |

场景技能已迁入独立样板仓库：

| 样板仓库 | 场景与内容 |
|------|------|
| [coding-template](https://github.com/MrSong9957/coding-template) | 编码：`rules/` 六件套、`check_docs.py` 门禁、comprehensive-testing 等 4 个技能、安全测试 Agent |
| [video-template](https://github.com/MrSong9957/video-template) | AIGC 视频：13 个视频与提示词技能 |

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

### 提交前校验（pre-commit）

新克隆本仓库后，执行一次以下命令启用 `.githooks/pre-commit`：

```bash
git config --local core.hooksPath .githooks
```

- 自动校验：`git commit` 时运行 `python scripts/check_vault.py --staged`（检查暂存区）。
- 全库巡检：`python scripts/check_vault.py --all`。
- 回归测试：`python -m unittest scripts/test_check_vault.py -v`。

详见 [[sources/projects/LLM-WIKI-ARCHITECTURE.md|架构决策记录]]
