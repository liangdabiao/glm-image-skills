# 旁白版 SOP · 图片 + edge-tts 说书（零视频积分）

**适用**：用户要「图片讲故事 / 说书」的效果、视频预算不足、或 R2V 成片效果不满意时的替代路线。**全程 0 积分**：关键帧（已验收的图片）+ edge-tts 旁白（免费）+ ffmpeg Ken Burns 推拉合成，不调用任何视频生成 API。

2026-12-08 实测：林冲·野猪林，14 镜 + 标题卡，成片 80.5 秒（720×960），0 积分，用户验收并要求固化为标准流程。

## 前置

- ffmpeg 在 PATH；Python 3.9+；`edge-tts` 已安装（`pip install --user edge-tts`；用 `python -I` 时把用户 site-packages 路径 append 进 sys.path）。
- 素材：**已验收的关键帧 PNG（每镜一张）**。关键帧还没验收就先走关键帧流程，旁白版不改变审图纪律。
- 中文字体：微软雅黑 `C:\Windows\Fonts\msyh.ttc` / 黑体 `simhei.ttf`（标题卡用）。

## 第 1 步 · 写旁白（免费，但要交用户确认文案）

- **说书体，简洁有力**：每镜一句（可带两三个短句），激动处用感叹号、短句、破折号推进；旁白必须跟该镜 scene 的情绪一致，从 story 的内心推导。
- 结构建议：`episode.json` 增加 `narration` 数组，与 keyframes 一一对应：

```json
"narration": [
  {"kf": "s1", "text": "八十万禁军教头林冲，一身本领——却被一把宝剑，骗进了白虎堂！"}
]
```

- **旁白文案要先贴给用户确认再合成**（免费也要确认，避免返工）。

## 第 2 步 · edge-tts 逐句合成

- 一个镜头一个 mp3（方便按句对时长）：`voice="zh-CN-YunjianNeural"（男声说书感）, rate="+8%"`；激动段落靠文案的感叹号与短句，不靠参数。
- 代码骨架：

```python
import edge_tts, asyncio
async def tts(text, dst):
    await edge_tts.Communicate(text, "zh-CN-YunjianNeural", rate="+8%").save(str(dst))
# 每句落盘 narr-<kf>.mp3，用 ffprobe 取时长
```

## 第 3 步 · 每镜片段（Ken Burns + 旁白）

- **时长**：片段 = 旁白时长 + 1.1s（前 0.4s 留白给情绪），帧数 = 时长 × fps（30）。
- **推拉交替**（防单调）：奇数镜缓推（zoom in），偶数镜缓拉（zoom out）。
- **防抖动**：先把图片 scale 放大三倍（2160:2880）再进 zoompan 输出 720×960。
- **旁白延迟 0.4s 进音轨**：`adelay=400|400,apad`。

```python
zp_in  = "min(zoom+0.0009,1.15)"
zp_out = "if(eq(on,1),1.15,max(zoom-0.0009,1.0))"
vf = (f"scale=2160:2880,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
      f":d={frames}:s=720x960:fps=30,format=yuv420p")
af = "aresample=44100,adelay=400|400,apad"
run(["ffmpeg", "-y", "-i", img, "-i", audio,
     "-filter_complex", f"[0:v]{vf}[v];[1:a]{af}[a]",
     "-map", "[v]", "-map", "[a]", "-t", f"{frames/30:.3f}",
     "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", clip_path])
```

- **标题卡（可选）**：PIL 画纸底 + 大字标题 + 一方朱红印章，静音 2.4s，同样做缓推。全片唯一一处"文字"，用户要求无字幕时跳过。

## 第 4 步 · 拼接交付

- 所有片段用**同一套编码参数**，`-f concat -safe 0 -i list.txt -c copy` 直接拼，不重编码。
- 交付：成片 + 旁白文案 + 总时长。抽帧贴给用户核对画面顺序，音轨效果由用户听后判断。

## 与 R2V 的选择

| | R2V（minimax/h3） | 旁白版（本流程） |
|---|---|---|
| 画面 | 人物真的动起来 | 图片静止 + 镜头推拉 |
| 对白 | 原生人声与口型 | 无对白，旁白讲述 |
| 花费 | 12 积分/秒 + 7 Context | **0** |
| 时长 | 单段 ≤15s，超长拆段拼接 | 无上限（旁白决定，实测 80.5s 一条过） |
| 风格稳定性 | 关键帧锚定 | 关键帧即画面，绝对不漂 |

- 用户点名「图片讲故事 / 说书 / 旁白」→ 直接走本流程。
- 用户没点名时，**报方案时把两条路线并报**（花费与效果差异），由用户选；余额不足时主动推荐本流程。

## 踩坑清单

- **`python -I` 找不到 edge_tts**：先 `pip install --user edge-tts`，运行脚本时 append 用户 site-packages 路径。
- **zoompan 直接用原图会抖**：必须先 `scale` 放大三倍再 zoompan 缩小输出。
- **拼接花屏 / 音画不同步**：各片段编码参数不一致导致；统一 `-crf 18 -preset fast -c:a aac -b:a 128k` 后 `-c copy` 拼接。
- **旁白别塞满**：句与句之间留 0.4s 起势、1s 尾韵，说书的"气口"比说满更重要。
- **旁白文案与 scene 情绪不一致** = 白做：文案从 story 与 scene 的情绪推导，写完贴给用户确认。
