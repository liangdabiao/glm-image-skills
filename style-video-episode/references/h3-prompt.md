# H3 提示词规范（用户教授的中文时间轴格式为标准）

来源：用户教授（2026-12-06）+ HuggingFace `MiniMaxAI/MiniMax-H3` 官方指南（仅作参数与能力参考）。**提示词用中文自然语言：风格句 + 时间轴分段 + `@ImageN` 逐镜引用关键帧。**

## 标准格式（R2V 全参考，多关键帧一条成片）

```
<风格句：中文正面描述，一两句，写足画面质感>

0-1.8s：<动作过程 + 运镜，文学化> @Image1
1.8-2.7s：<动作过程 + 运镜> @Image2
2.7-3.6s：<动作过程 + 运镜> @Image3
…（时间递增，覆盖全部时长；时值跟节奏曲线）

音效：<环境音/动作声，1–4 句>
配乐：<配乐，1–3 句或 无>
```

要点：

- **素材引用 token 是 `@Image1`、`@Image2`…**（按 content 数组里图片的传入顺序编号）。这是 H3 认识的唯一素材引用写法；写成 `@参考图N` 或漏写引用，模型会无视图片只照文字自己画（2026-12-06 鲁智深文学版教训）。
- **每段文字必须描述它引用的那张关键帧里真实存在的内容**——关键帧按分镜生成且逐张验收过，所以文案从分镜表来天然一致；提交前最后通读一遍确认无出入。
- 每镜保留完整动作过程（起势→动作→到位约 2 秒），时值跟节奏曲线。
- 风格句正面描述，**不写负面清单**（H3 无负面分支，禁令反而引入不要的概念）。
- **文学化（用户明令）**：感官细节、比喻、声势、情绪写足——"喝声如雷""落叶纷飞如骤雨""笑声如洪钟滚过纸面"；动作写过程不写结果；运镜写进句子（缓推/急拉/横移/跟摇/强震 + 幅度 + 速度）。
- 末镜骤停长驻：前面越快，结尾越静，冲击力来自对比。
- 音效/配乐单列两行；完全静音写"无"。

## 备用：FL2VA 英文模板（首帧+尾帧单镜插值，某镜补救时用）

第一行对齐声明（原样照抄，替换时间点）：

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 4.00-second mark of the target video.
```

空一行后：

```
integrated_multimodal_description: [Shot 1] <风格句> Picture 1 opens on … <运动过程> ... the frame settles into the exact pose, spacing, and composition established by Picture 2 at the end of the shot.

overall_soundscape: <1–4 句>

non_diegetic_music: <1–3 句或 N/A>
```

要点：FL2VA 倾向单镜连续插值；结尾必须"settles into … Picture 2"保证落位；同样不写负面清单、动作写过程、运镜三要素进句子。

## 曾被否决的写法（勿再使用）

- **官方英文六段式 R2V 模板**（subject_definitions / summary / retention_analysis / detailed_description…）：切镜成立但文风机器化，用户否决（"生成视频就变成机器化，非常差"）。
- **单条提示词内多分镜**（[Shot N] At 00:xx 硬切六镜）：中段风格漂、角色走样，用户否决。
- 根因：两种写法都是"文字重新想象画面"。标准做法的关键帧锚定（图按分镜生成 + 逐张验收 + @ImageN 逐镜引用）才是风格不漂的唯一保证。
