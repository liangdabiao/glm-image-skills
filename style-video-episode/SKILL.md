---
name: style-video-episode
description: 给已蒸馏的风格生成一集快切分镜短视频：先出分镜表报批，再逐张生成风格锁定的关键帧（用户审图），相邻关键帧用 MiniMax-H3 低档 FL2VA 出段（逐段交用户过目），最后 ffmpeg 硬切拼接成片。风格全程锁定在静帧上，镜头语言按动作强度分配时值。只要用户想基于参考图/蒸馏风格做视频、出分镜短片、做水墨动画，就使用本 skill。Use whenever the user wants a fast-cut stylized video episode from reference images or a distilled style.
user-invocable: true
---

# 风格视频成片 · Style Video Episode

把一种已锁定的画风做成一集**快切分镜短视频**：每个镜头两端都是风格锁定的关键帧静帧，MiniMax-H3 只负责在两帧之间插值运动，剪辑时硬切拼接——**切点永远落在锁定的静帧上，风格不漂移**。

方法论来自第一集实测（武松打虎，2026-12-06，用户验收"总体及格"并修订了镜头时值规则）。完整流程见 `references/sop.md`，H3 提示词规范见 `references/h3-prompt.md`，机械操作用 `scripts/video_pipeline.py`。

## 铁律（先读这个）

1. **视频和图片都花真钱。** 提交任何生成任务前，必须把方案（数量 / 时长 / 档位 / 总价）报给用户，批准后才能提交。脚本不带 `--yes` 只打印方案不花钱。
2. **每个付费阶段的产物必须用户亲自过目**（自查通过不算数），拿到明确"可以/继续"才进入下一个付费阶段。
3. 视频模型默认 `minimax/h3` **低档 480p**（12 积分/秒 + 7 Context/次）；不自选贵模型。
4. **镜头时值写节奏曲线，不查表**：先给整段定节奏形状，每镜时值由上下文决定。**每镜默认保留完整动作过程（起势→动作→到位，约 2 秒）**，H3 4 秒原片避开纯起势和纯定格再截取（`suggest` 命令测运动高峰）；砍成碎片式快切已被用户否定。分镜表连同节奏曲线一起报批。
5. 不主动处理水印、不主动合并图片——除非用户要求。

## 流程

### 第 1 步 · 写分镜表 episode.json（免费）

```json
{
  "title": "武松打虎",
  "slug": "wu-song-da-hu",
  "out_dir": ".",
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
    {"id": "kf-01", "scene": "<场景段：谁+动作瞬间+色块+道具线条+底面处理+留白>"}
  ],
  "r2v": {
    "subjects": ["Lin Chong, the black-robed spearman …"],
    "shots": [
      {"kf": "kf-01", "seconds": 0.9,
       "def": "<该镜画面的英文短述（进 Picture 定义）>",
       "action": "<英文运动过程 + 运镜三要素>"}
    ],
    "soundscape": "<英文 1–4 句>", "music": "<英文 1–3 句或 N/A>"
  },
  "clips": [
    {"id": "clip-1", "first": "kf-01", "last": "hero", "seconds": 2.0,
     "prompt": "<英文 FL2VA 正文（备用模式）>",
     "soundscape": "<英文>", "music": "<英文>"}
  ],
  "edit": [ {"clip": "clip-1", "take": [1.6, 3.9]} ],
  "out": "成片.mp4"
}
```

- 关键帧 `scene` 由脚本自动拼成完整出图提示词：风格锚定段逐字 + 场景段 + 中文负面清单；`character_ref`（可选）把已定稿的角色图作为第二参考，保人物一致。
- `r2v.shots[].def` / `action` 按官方 R2V 规范写英文（规范见 references/h3-prompt.md）；`clips` 备用模式按 FL2VA 模板写。

### 第 2 步 · 生成关键帧（≈15 积分/张，用户审图）

```bash
python scripts/video_pipeline.py episode.json plan          # 打印方案与总价，不花钱
python scripts/video_pipeline.py episode.json keyframes     # 需 --yes 才真正提交
```

提交前把 `plan` 的输出给用户批；生成完把关键帧拼图给用户审，不合格的重出（只花图钱）。

### 第 3 步 · R2V 一条成片（≈86 积分/6 秒，成片交用户过目）

```bash
python scripts/video_pipeline.py episode.json r2v          # 不带 --yes 只写 params-r2v.json 供报批检查
python scripts/video_pipeline.py episode.json r2v --yes    # 提交
```

episode.json 的 `r2v` 段：`shots`（每镜 `kf` 关键帧 id、`seconds` 时值、`def` 该镜画面英文短述、`action` 英文运动过程+运镜）、`subjects`（人物/道具英文定义）、`soundscape`、`music`。脚本自动生成官方 R2V 六段式提示词（subject_definitions / summary / retention_analysis / detailed_description / overall_soundscape / non_diegetic_music），每张关键帧以 `<Picture N>` 锚定对应镜头。

### 第 4 步 · 备用：FL2VA 分段（某镜不合格时的单镜补救）

```bash
python scripts/video_pipeline.py episode.json clips --test <clip-id> --yes   # 先测一段
python scripts/video_pipeline.py episode.json clips --yes                    # 通过后出其余段
python scripts/video_pipeline.py episode.json splice --out 成片.mp4          # 硬切拼接
```

### 第 5 步 · 交付

成片 + 关键帧审图页 + 账目（分段花费与总价）。

依赖：Python 3.9+、Pillow、ffmpeg（在 PATH）、apiz CLI（`apiz` 在 PATH）。

## 分工

- **你（模型）负责**：分镜创意、每镜时值、关键帧场景段、英文 FL2VA 运动描述、音效配乐文案——以及全部付费闸门（报批、送审、逐段确认）。
- **脚本负责**：提示词拼装、CDN 上传、role 标注、提交轮询下载、ffmpeg 剪辑拼接、余额与账目打印。
- **不要用生图/生视频模型替代脚本做机械步骤**；提示词清单必须一字不差。
