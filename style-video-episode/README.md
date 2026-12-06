# 风格视频成片 Skill · Style Video Episode

> [glm-image-skills](../README.md) 的两个看图 skill 之外的动作 skill：把已锁定的画风做成**一集快切分镜短视频**。风格蒸馏看 [图片风格蒸馏](../image-style-distill/README.md)。

## 核心思路：关键帧 + R2V 全参考

视频模型按提示词逐镜头重新想象，单条提示词写多分镜会**风格漂移、角色走样**。本 skill 分两步锁风格：

```
① 关键帧（≈15积分/张，逐张用户审）：
   每个镜头的起止瞬间先用 gpt-image-2.6-flare 定成静帧——风格锚定在便宜的图片端。

② R2V 一条成片（默认，86 积分/6 秒 vs FL2VA 分段 275）：
   全部关键帧以 reference_image 传入 MiniMax-H3，官方全参考模式（R2V）逐镜引用 <Picture N>，
   按节奏曲线切镜，一条任务出完整成片。

备用：某镜不合格时，用 FL2VA（首帧+尾帧）单独补那一段（55 积分/段）再硬切拼接。
```

★ 标准案例（燕青跳跃射击，2 镜 4 秒 85 积分，用户验收"本次任务非常成功"）：分镜表见 [examples/02-yan-qing-tiao-she/episode.json](examples/02-yan-qing-tiao-she/episode.json)；完整实测账目与全部教训见 [references/sop.md](references/sop.md)。

每个镜头都从一个风格锁定的静帧出发：即使运动中略漂，下一镜切进来立刻回到锁定帧。镜头语言（推拉摇移、跟拍、强震）写进每镜的英文提示词，互不干扰。

分镜关键帧（每镜保留完整动作过程）：

![分镜关键帧序列](docs/storyboard-keyframes.jpg)

成片抽帧（6.8 秒三镜；MP4 视频文件不随仓库分发，按本 README 流程可复现）：

![成片抽帧](docs/final-frames.jpg)

## 铁律（付费纪律）

1. 提交任何生成任务前，方案（数量/时长/档位/总价）报用户批准——`video_pipeline.py plan` 打印方案，`--yes` 才真正花钱。
2. **每个付费阶段的产物交用户亲自过目**，明确"可以"才进入下一阶段；自己检查通过不算数。
3. 视频模型默认 `minimax/h3` 低档 480p（12 积分/秒 + 7 Context/次）；不自选贵模型。
4. **镜头时值写节奏曲线，不查表**：每镜默认保留完整动作过程（起势→动作→到位约 2 秒），H3 4 秒原片用 `suggest` 命令测运动高峰再截取；砍成碎片式快切已被用户否定。
5. 不主动处理水印、不主动合并图片。

## 流程

| 步骤 | 命令 | 花费 |
|---|---|---|
| 1. 写分镜表 `episode.json`（免费，含 r2v.shots 与节奏曲线） | 手写，模板见 [examples/01-wu-song-da-hu/episode.json](examples/01-wu-song-da-hu/episode.json) | 0 |
| 2. 打印方案报批 | `video_pipeline.py <episode> plan` | 0 |
| 3. 生成关键帧 → **用户审图** | `… keyframes --yes` | 15/张 |
| 4. R2V 一条成片 → **成片送审** | `… r2v --yes`（不带 --yes 只写提示词文件供检查） | 12/秒 + 7 + 图 |
| 5. 备用：单镜补救 | `… clips --test <id> --yes` → `… clips --yes` → `… splice` | 55/段 |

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
