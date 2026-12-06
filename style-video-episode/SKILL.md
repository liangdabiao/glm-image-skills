---
name: style-video-episode
description: 把已蒸馏的画风做成一集动漫感分镜短视频：先写时间轴分镜（剧本），按分镜逐拍生成风格锁定关键帧（用户对照分镜审图），再用 MiniMax-H3 R2V 全参考一条出片（中文时间轴提示词 + @ImageN 逐镜引用关键帧）。风格全程锁定，文字与画面天然一致。只要用户想基于参考图/蒸馏风格做视频、出分镜短片、做水墨动画，就使用本 skill。Use whenever the user wants a fast-cut stylized video episode from reference images or a distilled style.
user-invocable: true
---

# 风格视频成片 · Style Video Episode

把一种已锁定的画风做成一集**动漫感分镜短视频**。核心是「关键帧法」：

1. **先写时间轴分镜**——这是剧本：每个镜头一个动作拍子，时值跟节奏曲线走。
2. **按分镜逐拍生成关键帧**——每张关键帧只演它那一拍；图是按剧本拍的定妆照。
3. **对照分镜审关键帧**——这张图演的是不是它该演的那一拍？不像就改 scene 重出图（图片便宜），**绝不改分镜迁就歪图**。
4. **R2V 一条成片**——全部关键帧传给 MiniMax-H3 全参考模式，中文时间轴提示词逐镜引用 `@ImageN`，文字与画面天然一致（关键帧就是按这段文字生成的）。

流程细节见 `references/sop.md`，提示词格式见 `references/h3-prompt.md`，机械操作用 `scripts/video_pipeline.py`。

## 铁律（先读这个）

1. **视频和图片都花真钱。** 提交任何生成任务前，方案（数量 / 时长 / 档位 / 总价）报用户批准；脚本不带 `--yes` 只打印方案和提示词文件，不花钱。
2. **每个付费阶段的产物交用户亲自过目**（自查不算数），拿到明确"可以/继续"才进入下一阶段。
3. 视频模型默认 `minimax/h3` **低档 480p**（12 积分/秒 + 7 Context/次）；不自选贵模型。
4. **顺序不可颠倒**：分镜是剧本，关键帧是按剧本拍的定妆照；图不像就重出图，绝不改分镜迁就歪图。
5. **每镜保留完整动作过程**（起势→动作→到位，约 2 秒）；碎片式快切已被用户否定。
6. **提示词必须文学化**：感官、比喻、声势、情绪写足，动作写过程不写结果；不写负面清单（H3 无负面分支）。
7. 不主动处理水印、不主动合并图片——除非用户要求。

## 流程

### 第 1 步 · 写分镜表 episode.json（免费）

```json
{
  "title": "武松打虎", "slug": "wu-song-da-hu",
  "style": {
    "anchor_cn": "…风格锚定段逐字，{ratio} 已换成目标画幅…",
    "negative_cn": ["不要照片写实", "…"],
    "style_ref": "ref-c.png",
    "character_ref": "hero.png",
    "character_note": "参考图二的人物沿用其长相与服饰",
    "quality": "low", "size": "1K", "ratio": "3:4",
    "video_resolution": "480p", "video_ratio": "3:4"
  },
  "keyframes": [
    {"id": "kf-01", "scene": "<这一拍的静态画面：谁+动作瞬间+色块+道具线条+底面处理+留白>"}
  ],
  "r2v": {
    "style_sentence": "中国写意水墨速写风格：…（可选，不填用内置默认）",
    "shots": [
      {"kf": "kf-01", "seconds": 1.8, "action": "<这一拍的动作过程+运镜，文学化中文>"}
    ],
    "soundscape": "<音效，1–4 句>", "music": "<配乐，1–3 句或 无>"
  },
  "edit": [ {"clip": "clip-1", "take": [1.6, 3.9]} ],
  "out": "成片.mp4"
}
```

- `keyframes` 与 `r2v.shots` 一一对应：一张关键帧 = 一镜的定格瞬间；`seconds` 是该镜在成片里的时值（节奏曲线）。
- `r2v.shots[].action` 是中文文学化描述——**这一段在 R2V 审批通过后照抄进时间轴**，与关键帧同源，天然一致。
- `clips` 只在备用模式（单镜补救）时需要。

### 第 2 步 · 按分镜生成关键帧（≈15 积分/张）→ 对照分镜审图

```bash
python scripts/video_pipeline.py episode.json plan          # 打印方案与总价，不花钱
python scripts/video_pipeline.py episode.json keyframes     # 需 --yes 才真正提交
```

审图标准只有一条：**这张图演的是不是分镜表里它该演的那一拍？** 不像 → 改这张的 `scene` 重出，直到像。审核被安全系统拒绝的描述，把"击打结果"改写成"攻防动作"再试。

### 第 3 步 · R2V 一条成片（≈12 积分/秒 + 7 Context + 7/超额图，成片交用户过目）

```bash
python scripts/video_pipeline.py episode.json r2v          # 不带 --yes 只打印方案并写 params-r2v.json
python scripts/video_pipeline.py episode.json r2v --yes    # 提交
```

脚本把 `r2v.shots` 拼成中文时间轴提示词：`0-1.8s：<action> @Image1`、`1.8-2.7s：<action> @Image2`……`@ImageN` 按关键帧传入顺序编号，**必须用 @ImageN，写成别的（如 @参考图N）模型不认识**。成片下载后立即给用户看。

### 第 4 步 · 备用：FL2VA 分段（某镜 R2V 不合格时的单镜补救）

```bash
python scripts/video_pipeline.py episode.json clips --test <clip-id> --yes   # 先测一段
python scripts/video_pipeline.py episode.json clips --yes                    # 通过后出其余段
python scripts/video_pipeline.py episode.json splice --out 成片.mp4          # 硬切拼接
```

### 第 5 步 · 交付

成片 + 关键帧审图页 + 账目（各阶段花费与总价）。GIF 等衍生格式按用户要求出。

依赖：Python 3.9+、Pillow、numpy、ffmpeg（在 PATH）、apiz CLI（`apiz` 在 PATH）。

## 分工

- **你（模型）负责**：分镜创意与节奏曲线、关键帧场景段、时间轴文学描述、音效配乐文案——以及全部付费闸门（报批、送审、逐段确认）。
- **脚本负责**：提示词拼装、CDN 上传、role 标注、提交轮询下载、ffmpeg 剪辑拼接、余额与账目打印。
- **不要用生图/生视频模型替代脚本做机械步骤**；提示词清单必须一字不差。
