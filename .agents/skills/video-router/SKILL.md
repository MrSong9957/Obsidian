---
name: video-router
description: 视频制作技能总入口，只路由不产出。要写视频提示词、把小说或梗概改成剧本、强化剧本钩子、设计表演、做武打片段、设计粒子特效、补场景机位，或视频提示词被拒、被安全版权审核拦截时，先由本技能判断该调用哪个技能，再交由其全权执行。
---

# 视频技能路由

本技能只判断「什么时候调用什么技能」。调用后，流程与产物由被调技能全权决定，本技能不干涉。一个任务可以依次命中多条，按需逐个调用。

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
| 提示词提交被拒、改词仍不通过 | byted-ark-seedance-pe |
| 安全、版权或相似度审核拦截 | safety-copyright-check |

生图提示词组装（对标《凡人百世书》的国风3D漫剧角色、场景图，含垫图图生图）：[AI国风3D漫剧提示词组装技能参考文档](references/AI国风3D漫剧提示词组装技能参考文档.md)
