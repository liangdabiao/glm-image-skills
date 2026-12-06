# H3 提示词规范（MiniMax 官方指南实测摘要）

来源：HuggingFace `MiniMaxAI/MiniMax-H3` → `docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md`（ComfyUI 文档有中文摘要）。提示词**用英文**。

## FL2VA（首帧+尾帧，本 skill 的主力模式）

第一行是对齐声明（原样照抄，替换时间点）：

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 4.00-second mark of the target video.
```

空一行后是三个字段：

```
integrated_multimodal_description: [Shot 1] <风格句> <首帧锚定> <运动过程> ... the frame settles into the exact pose, spacing, and composition established by Picture 2 at the end of the shot.

overall_soundscape: <1–4 句环境音/动作音/非语言声>

non_diegetic_music: <1–3 句配乐；没有写 N/A>
```

写作规则：

- **`[Shot 1]` 开头先写风格句**（从参考图继承，正面描述）。本风格用：
  `2D-animated, loose Chinese xieyi ink-wash gesture-sketch style: figures built from flat ink slabs and hair-thin unbroken arcs, pale warm-grey paper with vast empty margins, almost monochrome with one small vermilion accent, each detail takes at most two or three strokes.`
- **首帧锚定**：明确 "Picture 1 opens on …"，说明构图、人物、姿势与参考图一致。
- **动作写过程不写结果**："she turns and walks to the door"，不是 "she is at the door"。
- **运镜三要素写进句子里**（类型 + 幅度 + 速度）：`The camera pushes in with small amplitude at fast speed` / `trucks right with large amplitude at fast speed` / `shakes strongly` / `pulls out … then settles`。
- **结尾落位**：`... the frame settles into the exact pose, spacing, and composition established by Picture 2 at the end of the shot.`（保证尾帧到位，剪辑切点才准）。
- **不写负面清单**：H3 cfg=1 没有负面分支，禁令反而把不要的概念引进来。要"没有 X"就正面写"保持 Y"。
- 对白用 `<d>` 标签 + 说话人 ID `(S1)`；屏幕文字用英文双引号逐字照抄。
- 多镜（单条提示词内 `[Shot 2] At 00:03.500, the camera cuts to ...`）**可用但不要用于本风格成片**：切镜成立但中段风格漂、角色走样。风格成片一律走关键帧 + FL2VA 分段。

## I2VA（只有首帧，用于单镜角色展示）

首行：`For the target video, at 0.00 seconds into the target video, Picture 1 (from [Shot 1]) is fully referenced.` 其余字段同上；正文从首帧出发 "develop forward"。

## 音频字段

- `overall_soundscape`：环境声、动作声、非语言人声，1–4 句连续段落；完全静音写 `N/A`。
- `non_diegetic_music`：只写观众听到的配乐（乐器/速度/节奏/强弱变化，不写抽象情绪词），1–3 句；没有写 `N/A`。
