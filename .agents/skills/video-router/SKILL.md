---
name: video-router
description: 视频制作技能总入口。端到端成片按主流工作流推进：先检查核心资产图（缺则先用文生图技能生成补齐），再按统一模板写 30 秒提示词一次性提交生成视频，启动独立子代理审核提示词并修改，成片反馈先升版审核维度再改词再审、循环迭代到成片可直接使用。单项需求要写视频提示词、写文生图提示词或生成文生图、把小说或梗概改成剧本、强化剧本钩子、设计表演、做武打片段、设计粒子特效、补场景机位，或视频提示词被拒、被安全版权审核拦截时，按路由表调用对应技能，由其全权执行。写视频提示词时，产出一律按 references/prompt-template.md 的统一模板撰写。
---

# 视频技能路由

本技能是视频制作总入口。端到端成片任务按下方「主流工作流」推进；单项子任务按路由表调用对应技能，调用后流程与产物由被调技能全权决定，本技能不干涉。一个任务可以依次命中多条，按需逐个调用。

## 主流工作流（端到端成片）

1. **资产检查**：盘点本次需求所需核心资产（角色四视图、场景、关键道具、姿态图或首帧），对照 `generated-images/` 现有文件；缺的先调 text-to-image-prompt 补齐（场景多机位资产走 scene-multi-angle），齐了再写词。
2. **写 30 秒提示词**：按 [references/prompt-template.md](references/prompt-template.md) 四段结构（概要→参考素材绑定→整体设定→分镜设计）撰写，格式要求优先于被调技能自身的格式规定；**该模板已锁定**：四段结构与分镜单段句式不得增删、改名或拆分，三问/四职能/自检表等审核内容不得写进提交词正文；默认 30 秒单次生成（Seedance `duration=30`），提交参数与插件规则见 [references/video-generation-plugins.md](references/video-generation-plugins.md)；用户明确要求其他时长时从其要求。
3. **独立审核**：调用 [video-prompt-review](../video-prompt-review/SKILL.md) 技能——由其启动无本会话上下文的独立子代理（通则必跑，命中真人表演／粒子技能／功夫模板时另启专项），只审不改；按汇总审核意见修改提示词后一次性提交生成，成片按 [references/watermark-removal-video.md](references/watermark-removal-video.md) 去水印后交付审看。
4. **成片反馈闭环**：用户指出成片问题后，先把问题沉淀进 `video-prompt-review` 对应审核模板（通则或专项，升版并在版本记录留痕），再按新标准修改提示词，并再次启动新的独立子代理审核，通过后重新提交生成。
5. **迭代**：重复「审核 → 修改提示词 → 反馈并升版审核子代理」，每轮复盘「审核为什么没拦住」，把新缺陷固化成新检查项，直到成片可直接使用。

## 路由表

| 情况 | 调用 |
|---|---|
| 小说正文、节选或梗概改成剧本 | novel-to-script |
| 已有剧本，要强化开场、冲突或集尾钩子 | opening-retention |
| 真人写实剧情的表演设计、打磨或修正 | character-acting |
| 玄幻漫剧武打片段 | xuanhuan-fight-scene |
| 写实功夫一对二打斗提示词 | kungfu-fight-prompt |
| 粒子、技能、法术等特效设计 | particle-effects |
| 已有场景基准图，要补充拍摄机位 | scene-multi-angle |
| 写或优化 Seedance 视频提示词 | byted-sol-seedance-prompt |
| 提交生成前审核视频提示词、复审，或回填审核标准与版本记录 | video-prompt-review |
| 提示词提交被拒、改词仍不通过 | byted-ark-seedance-pe |
| 安全、版权或相似度审核拦截 | safety-copyright-check |
| 文生图提示词组装与生成（默认16:9；先问需求，审核确认后再生成） | text-to-image-prompt |

## 跨技能通则

以下内容不属于某一个技能，任何视频任务都可以先读，读完再按上表选技能：

| 情况 | 读取 |
|---|---|
| 要写视频提示词（无论路由到哪个技能，格式一律以这份统一模板为准） | [references/prompt-template.md](references/prompt-template.md) |
| 要决定一镜用哪个手法（景别／机位／运镜／光）、查观众位置或某类戏的镜头气质，或排镜头顺序、判断何时切镜、分配景别与轴线 | [references/shot-design.md](references/shot-design.md) |
| 要查景别与视角的标准叫法 | [references/camera-library.md](references/camera-library.md) |
| 要查视频术语大白话解释、12 字段写法、AI 漫剧画风/特效/题材黑话、翻车补丁或一页速记卡 | [references/video-terms-and-prompt-handbook.md](references/video-terms-and-prompt-handbook.md) |
| 要找 AI 漫剧画风参考图或特效示意参考图（配手册第 4 节） | `references/参考图/`（9 张画风参考）、`references/特效表图/`（15 张特效示意） |
| 要为一段戏找参考片、搜名场面截图或把截图当垫图 | [references/reference-pad.md](references/reference-pad.md) |
| 要去掉视频画面里的水印 | [references/watermark-removal-video.md](references/watermark-removal-video.md) |
| 要直接调插件生成视频（Seedance video-generation / happyhorse-video 选型、参数、计费、轮询） | [references/video-generation-plugins.md](references/video-generation-plugins.md) |
| 要直接调插件生成图片（image-generation 参数、改图、报错处理） | [references/image-generation-plugin.md](references/image-generation-plugin.md) |
