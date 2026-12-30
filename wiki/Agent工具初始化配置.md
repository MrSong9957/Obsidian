---
name: Agent 工具初始化配置
description: 新项目初始化入口——按场景克隆样板仓库（编码 coding-template、视频 video-template），再验证双层规则与项目技能加载
type: concept
updated: 2026-12-30
tags: [agent, setup, agents-md, claude-md, checklist]
source: self
---

# Agent 工具初始化配置

新项目初始化已样板化：按场景克隆对应样板仓库，不再从 Obsidian 仓库复制文件。

### 场景与样板仓库

| 场景 | 样板仓库 | 仓库内容 |
|---|---|---|
| 编码 | [coding-template](https://github.com/MrSong9957/coding-template) | `AGENTS.md`、`rules/` 六件套、`check_docs.py` 门禁、4 个技能、安全测试 Agent 定义 |
| AIGC 视频 | [video-template](https://github.com/MrSong9957/video-template) | `AGENTS.md`、13 个视频与提示词技能 |

### 初始化步骤

1. `git clone https://github.com/MrSong9957/<样板仓库名> <项目目录>`。
2. 按需把项目目录改名为正式项目名。
3. 新开会话，确认加载了项目 `AGENTS.md` 与 `.agents/skills/` 技能清单。
4. 编码场景在项目根运行 `python rules/scripts/check_docs.py`，确认门禁全绿。
5. 视频场景确认 13 个技能全部被识别。

异常：克隆或推送失败时，先确认代理 `127.0.0.1:7890` 可用，再重试一次。

### 全局环境前提

- 全局只有规则文件（如 `~/.zcode/AGENTS.md`），没有全局技能。
- Obsidian 仓库只作知识库，不提供部署文件。

### 相关概念

- [[wiki/AGENTS-md-base|AGENTS.md 双层架构模板]] — 双层规则的内容依据
- [[wiki/agents-md-claude-md|AGENTS.md 与 CLAUDE.md 配置关系]] — `@AGENTS.md` 导入方案的层级规则与四档配置
