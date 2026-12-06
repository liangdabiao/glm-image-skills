# 风格视频成片 Skill · Style Video Episode

> [glm-image-skills](../README.md) 的两个看图 skill 之外的动作 skill：把已锁定的画风做成**一集快切分镜短视频**。风格蒸馏看 [图片风格蒸馏](../image-style-distill/README.md)。

## 核心思路：关键帧法

视频模型按提示词逐镜头重新想象，单条提示词写多分镜会**风格漂移、角色走样**。本 skill 把风格锚定转移到便宜的图片端：

```
关键帧A → 关键帧B → 关键帧C → 关键帧D      ← 图片端（≈15积分/张，可反复重出，逐张用户审）
   └─FL2VA─┘└─FL2VA─┘└─FL2VA─┘              ← 视频端（55积分/段，MiniMax-H3 只负责两帧之间动起来）
        各裁 1.5–2s 硬切拼接 = 成片（免费）
```

每个镜头的两端都是风格锁定的静帧：即使插值中途略漂，下一刀切进来立刻回到锁定帧。镜头语言（推拉摇移、跟拍、强震）写进每段的英文提示词，互不干扰。

分镜关键帧（每镜保留完整动作过程）：

![分镜关键帧序列](docs/storyboard-keyframes.jpg)

成片抽帧（6.8 秒三镜；MP4 视频文件不随仓库分发，按本 README 流程可复现）：

![成片抽帧](docs/final-frames.jpg)

## 铁律（付费纪律）

1. 提交任何生成任务前，方案（数量/时长/档位/总价）报用户批准——`video_pipeline.py plan` 打印方案，`--yes` 才真正花钱。
2. **每个付费阶段的产物交用户亲自过目**，明确"可以"才进入下一阶段；自己检查通过不算数。
3. 视频模型默认 `minimax/h3` 低档 480p（12 积分/秒 + 7 Context/次）；不自选贵模型。
4. **镜头时值跟着动作强度走**：打击 ≈1 秒、定场/收势 2–2.5 秒，绝不每镜等长；每镜秒数写进分镜表随方案报批。
5. 不主动处理水印、不主动合并图片。

## 流程

| 步骤 | 命令 | 花费 |
|---|---|---|
| 1. 写分镜表 `episode.json`（免费） | 手写，模板见 [examples/01-wu-song-da-hu/episode.json](examples/01-wu-song-da-hu/episode.json) | 0 |
| 2. 打印方案报批 | `video_pipeline.py <episode> plan` | 0 |
| 3. 生成关键帧 → **用户审图** | `… keyframes --yes` | 15/张 |
| 4. 逐段出片 → **逐段送审** | `… clips --test <id> --yes`，通过后 `… clips --yes` | 55/段 |
| 5. 拼接成片 | `… splice --out 成片.mp4` | 0 |

## episode.json 结构

```json
{
  "title": "武松打虎", "slug": "wu-song-da-hu",
  "style": { "anchor_cn": "风格锚定段逐字", "negative_cn": ["…"],
             "style_ref": "style-ref.png", "quality": "low",
             "ratio": "3:4", "video_resolution": "480p" },
  "keyframes": [ {"id": "kf-01", "scene": "<场景段：谁+动作瞬间+色块+道具线条+底面+留白>"},
                 {"id": "hero", "scene": "…", "path": "hero.png"} ],
  "clip_duration": 4,
  "clips": [ {"id": "clip-1", "first": "kf-01", "last": "hero", "seconds": 2.3,
              "prompt": "<英文 FL2VA 正文>", "soundscape": "<英文>", "music": "<英文>"} ],
  "edit": [ {"clip": "clip-1", "take": [1.6, 3.9]} ],
  "out": "成片.mp4"
}
```

- 关键帧提示词由脚本拼装：锚定段逐字 + 场景段 + 中文负面清单（出图用）。
- `clips[].prompt` 按官方 FL2VA 模板写英文正文（对齐首行和字段名由脚本补齐），规范见 [references/h3-prompt.md](references/h3-prompt.md)。
- `edit.take` 是每段在 4 秒原片里的截取区间，落点必须保住尾帧到位。

## 方法论与细节

- 分镜、时值、付费纪律、踩过的坑：[references/sop.md](references/sop.md)
- H3 提示词官方规范摘要：[references/h3-prompt.md](references/h3-prompt.md)
- 视频模型走 [apiz](https://apiz.ai) CLI；图片模型 `apiz/gpt-image-2.6-flare`。

## 依赖

Python 3.9+、Pillow、ffmpeg（在 PATH）、apiz CLI（登录过 `apiz` 账号）。

## License

代码部分 MIT。示例成片与关键帧为 AI 生成的测试素材。
