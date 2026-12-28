# 视频生成插件直连：video-generation（Seedance）与 happyhorse-video

两个插件都是 Z.ai 服务端的视频生成直连通道，配套技能为 `video-generation:generate-video` 和 `happyhorse-video:generate-happyhorse-video`。本文只管「直接调插件出片」；提示词怎么写仍走路由表（统一模板 + 对应子技能），成片都带「Z.AI生成」右下角水印（去水印见 [watermark-removal-video.md](watermark-removal-video.md)）。

## 选型对比

| | video-generation | happyhorse-video |
|---|---|---|
| 模型 | Seedance | HappyHorse |
| 时长 | 4–30 秒（-1=模型自定），默认 4 | 3–15 秒，默认 5 |
| 分辨率 | 无分辨率参数，实测出片 854×480 | 480P / 720P / 1080P，默认 720P |
| 画幅 | 16:9、4:3、1:1、3:4、9:16、21:9、adaptive | 上述外多 4:5、5:4、9:21（共 9 种） |
| 参考素材 | 图 ≤9 + 视频 ≤3（仅 https/asset://）+ 音频 ≤3（wav/mp3） | 图 1–9 张 |
| 首尾帧 | first_frame + last_frame 成对 | 仅 first_frame |
| 输出声音 | generate_audio 可控（默认有声） | 不可控 |
| 计费 | 消耗 Coding Plan 额度 | 按秒×分辨率（720P 5 秒 ≈4.8 元），失败免费 |

选型口诀：要 Seedance 语义、参考视频、尾帧、可控声音、30 秒长镜 → video-generation；要 1080P、竖版特殊画幅、按任务计费 → happyhorse-video。用户没要求变体、加长、升分辨率就不要主动做（都要花钱）。

## 各自要点

- **模式三选一（互斥）**：纯文本 / 首帧图生视频 / 参考素材生视频。Seedance 的帧与参考素材互斥；配 first_frame 时画幅只能省略或 `adaptive`。
- **happyhorse 用参考图**：提示词按顺序写 `[Image 1]`…`[Image 9]` 指代；first_frame 宽高都 ≥300px，参考图短边 ≥400px。
- **Seedance 声音**：调用前必须用 AskUserQuestion 问「需要 / 不需要」（用户原话说清了才免问）；`audios` 是输入参考音频，不决定输出有没有声；事后不要用别的工具加减音频。
- **体积限制**：本地图片 png/jpeg/webp ≤10MiB（自动上传）；Seedance 本地音频单文件 ≤2MiB、整请求 ≤4MiB，超了改用 https。
- **prompt**：写清主体、动作、场景、运镜、风格，用用户语言；happyhorse 上游只取前 2500 个中文字符。

## 通用调用规则

1. 每次调 generate 都是**提交新任务并扣费**；等不完会返回 `task_id` → 改调 get_video_result / get_happyhorse_video_result 轮询（同 task_id + 同 output_path），绝不重复调 generate。
2. 返回「提交未确认」并给了 `request_id` → 稍后用**完全相同的参数 + 该 request_id** 重放，不会重复扣费。
3. `output_path` 只在用户指定位置时传（目标文件已存在则不覆盖）；默认存工作区 `generated-videos/`。返回的 URL 是临时的，交付一律报工作区文件路径。
4. 报错照实转述并停手：Coding Plan 消息=当前连接无订阅；Z.ai 账号消息=账号要绑手机号（海外用邮箱）；内容审核失败=换词或换素材重试，原样重试无意义。禁止拿 SVG/HTML 或任何自制动画顶替成品。
