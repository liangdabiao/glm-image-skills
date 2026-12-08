# 风格视频成片 Skill · Style Video Episode

> [glm-image-skills](../README.md) 的两个看图 skill 之外的动作 skill：把已锁定的画风做成**一集动漫感分镜短视频**。风格蒸馏看 [图片风格蒸馏](../image-style-distill/README.md)。

## 核心思路：关键帧 + R2V 全参考

视频模型按提示词逐镜头重新想象，单条提示词写多分镜会**风格漂移、角色走样**。本 skill 分两步锁风格：

```
① 关键帧（≈15积分/张，逐张用户审）：
   每个镜头的起止瞬间先用 gpt-image-2.6-flare 定成静帧——风格锚定在便宜的图片端。

② R2V 一条成片（默认，86 积分/6 秒 vs FL2VA 分段 275）：
   全部关键帧以 reference_image 传入 MiniMax-H3，中文时间轴提示词逐镜引用 @ImageN，
   按节奏曲线切镜，一条任务出完整成片。

备用：某镜不合格时，用 FL2VA（首帧+尾帧）单独补那一段（55 积分/段）再硬切拼接。
```

★ 标准案例（燕青跳跃射击，2 镜 4 秒 85 积分，用户验收"本次任务非常成功"）：分镜表见 [examples/02-yan-qing-tiao-she/episode.json](examples/02-yan-qing-tiao-she/episode.json)；完整实测账目与全部教训见 [references/sop.md](references/sop.md)。

每个镜头都从一个风格锁定的静帧出发：即使运动中略漂，下一镜切进来立刻回到锁定帧。镜头语言（推拉摇移、跟拍、强震）写进每镜的中文时间轴描述，互不干扰。

分镜关键帧（每镜保留完整动作过程）：

![分镜关键帧序列](docs/storyboard-keyframes.jpg)

成片抽帧（MP4 视频文件不随仓库分发，按本 README 流程可复现）：

![成片抽帧](docs/final-frames.jpg)

## 铁律（付费纪律）

1. 提交任何生成任务前，方案（数量/时长/档位/总价）报用户批准；不带确认不花钱。
2. **每个付费阶段的产物交用户亲自过目**，明确"可以"才进入下一阶段；自己检查通过不算数。
3. 视频模型默认 `minimax/h3` 低档 480p（12 积分/秒 + 7 Context/次）；不自选贵模型。
4. **镜头时值写节奏曲线，不查表**：每镜默认保留完整动作过程（起势→动作→到位约 2 秒），截取窗口用帧差能量测运动高峰；砍成碎片式快切已被用户否定。
5. 不主动处理水印、不主动合并图片。

## 流程

| 步骤 | 做法 | 花费 |
|---|---|---|
| 1. 写剧本与分镜 `episode.json`（免费：story 内核 + 每镜拍子 / 时值 / 台词） | 手写，模板见 [examples/02-yan-qing-tiao-she/episode.json](examples/02-yan-qing-tiao-she/episode.json) | 0 |
| 2. 生成关键帧 → **整批交用户审图**（AI 只客观核对：错型 / 多人物 / 漏台词） | 运行时代码（[references/recipes.md](references/recipes.md) ①） | 15/张 |
| 3. R2V 一条成片 → **成片送审** | 运行时代码（[references/recipes.md](references/recipes.md) ②③） | 12/秒 + 7 + 图 |
| 3b. 备选：旁白版（图片 + edge-tts 说书，零视频积分） | 运行时代码，见 [references/narrated-slideshow.md](references/narrated-slideshow.md) | **0** |
| 4. 备用：单镜补救 + 硬切拼接 | 运行时代码（[references/recipes.md](references/recipes.md) ④） | 55/段 |

**本 skill 不带成品脚本**：每集的镜头数、人物参考、时值、引用关系都不同，代码在运行时按 [references/recipes.md](references/recipes.md) 的实战模板现写现用，提交前按模板末尾的自查清单核对。

## episode.json 结构

```json
{
  "title": "燕青跳跃射击", "slug": "yan-qing-tiao-she",
  "story": { "logline": "<一句话内核：这场戏讲什么>",
             "characters": { "<角色>": "<此刻的内心——表情与动作从这里推导>" } },
  "style": { "anchor_cn": "风格锚定段逐字", "negative_cn": ["…"],
             "style_ref": "style-ref.png", "character_ref": "已定稿角色成图.png",
             "character_note": "参考图二的人物沿用其长相与服饰",
             "quality": "low", "ratio": "3:4", "video_resolution": "480p", "video_ratio": "3:4" },
  "keyframes": [ {"id": "kf-01", "person": true, "scene": "<情绪句开头 + 这一拍定格瞬间的静态画面>"} ],
  "r2v": { "shots": [ {"kf": "kf-01", "seconds": 2.0, "action": "<中文文学化的动作过程+运镜>",
                      "line": "<可选：谁在什么语气下说什么台词>"} ],
           "soundscape": "<音效>", "music": "<配乐>" },
  "out": "成片.mp4"
}
```

- `story`：**先写这个**。logline 一句话说清这场戏讲什么；characters 写每个角色此刻的内心。后面所有 scene 的表情句都从这里推导——不写 story 就开分镜，写出来的只是姿势清单。
- `keyframes[].scene`：给图片模型——**情绪句开头**（每个角色表情单独成句：眼神 + 眉 + 嘴角）+ 风格锚定段逐字 + 这一拍定格画面 + 中文负面清单；`person: false` 的空镜不写人物、不挂人物参考。悲戏禁「笑」字。
- `r2v.shots[].action`：给视频模型的中文时间轴——**逐镜引用它自己的关键帧（@ImageN），文字与画面同源**。
- `r2v.shots[].line`：**对白**。H3 原生出人声与口型，有台词的镜就写谁、什么语气、说什么；台词同时写进该镜关键帧的 scene（嘴轻启、在说话）；说话镜必须人物入画、嘴部可见，空镜与背影不挂台词。写法见 [references/h3-prompt.md](references/h3-prompt.md#对白写法)。
- 人物一致性：第一张有关键帧人物。有人物的镜以第一张为人物参考，空镜不挂。
- 格式规范全文见 [references/h3-prompt.md](references/h3-prompt.md)。

## 方法论与细节

- **审图权在用户**：AI 只客观核对（人物错型 / 剧本外人物 / 漏台词 / 文件损坏），像不像、好不好由用户判断，重出由用户点名——不自审自判重出。
- **剧本先行**：先写 story（内核 + 角色内心），表情从内心推导，动作从表情推导。
- **两条出片路线**：R2V（人物动起来、原生对白，12 积分/秒）或旁白版（图片 + edge-tts 说书，零积分）；用户点名说书 / 预算不足时走旁白版——[references/narrated-slideshow.md](references/narrated-slideshow.md)。
- 分镜、时值、付费纪律、踩过的坑、实测账目：[references/sop.md](references/sop.md)
- H3 提示词格式（中文时间轴 + @ImageN；FL2VA 英文备用模板）：[references/h3-prompt.md](references/h3-prompt.md)
- 运行时代码配方：[references/recipes.md](references/recipes.md)
- 视频模型走 [apiz](https://apiz.ai) CLI；图片模型 `apiz/gpt-image-2.6-flare`。

## 依赖

Python 3.9+、Pillow、numpy、ffmpeg（在 PATH）、apiz CLI（登录过 `apiz` 账号）。

## License

代码部分 MIT。示例关键帧为 AI 生成的测试素材。
