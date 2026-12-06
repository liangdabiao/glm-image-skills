# 运行时代码配方 · Recipes

**本 skill 不带成品脚本。** 代码在运行时按当前这一集的实际情况现写现用——下面是经过实战验证的模板，照抄结构、按本集适配（镜头数、人物参考、时值、文件路径都因集而异）。

## 通用纪律

- 参数一律 Python 写文件或 `subprocess` 传递；**禁止 bash 管道传中文/URL/任务 ID**（Windows CRLF 会静默丢参数，曾浪费 162 积分）。
- 提交前自查：`@ImageN` token 齐全且无 `@参考图N` 残留、图片 URL 数量正确、时长 = 各镜时值之和、无负面词。
- 每个任务 ID 与产物 URL 立即落盘（`task-<id>.json`、`urls.json` 缓存），中断后可免费找回已付款任务。
- 下载带重试（网络抖动会 IncompleteRead）；上传失败重试 3 次仍失败就停下反馈用户。

## ① 关键帧生成（gpt-image-2.6-flare）

```python
# 每张关键帧一次任务；要点：
#   - scene = 风格锚定段逐字 + 该拍静态画面 + 中文负面清单
#   - 第 1 张有人物的图生成后，后续有人物的图都把它作为第二参考（人物一致性链）
#   - 空镜（person=False）不传任何人物参考，scene 里声明"画面中不出现任何人物"
import json, subprocess, urllib.request, time
from pathlib import Path

STYLE_REF_URL = "已上传的风格参考图 URL"      # apiz upload 取 public_url，建 urls.json 缓存复用
CHAIN_URL = None                              # 第 1 张关键帧上传后填它的 URL

def gen_keyframe(kf_id, prompt, char_ref_url=None):
    refs = [STYLE_REF_URL] + ([CHAIN_URL or char_ref_url] if (CHAIN_URL or char_ref_url) else [])
    params = {"prompt": prompt, "quality": "low", "aspect_ratio": "3:4", "size": "1K",
              "reference_image_urls": refs}
    r = subprocess.run(["apiz", "generate", kf_id, "--model", "apiz/gpt-image-2.6-flare",
                        "--params", json.dumps(params, ensure_ascii=False)],
                       capture_output=True, text=True, encoding="utf-8", timeout=300)
    tid = json.loads(r.stdout[r.stdout.index("{"):])["task_id"]
    Path(f"task-{kf_id}.json").write_text(r.stdout, encoding="utf-8")   # 任务号落盘，中断可免费找回
    while True:
        d = apiz_tasks_get(tid)
        if d["status"] in ("completed", "failed"):
            return d
        time.sleep(10)

def apiz_tasks_get(tid):
    r = subprocess.run(["apiz", "tasks", "get", tid], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    return json.loads(r.stdout[r.stdout.index("{"):])
```

下载图片带重试 + 完整性校验（IncompleteRead 是常态）：

```python
def fetch(url, dst, tries=3):
    import io
    for i in range(tries):
        try:
            data = urllib.request.urlopen(url, timeout=120).read()
            Image.open(io.BytesIO(data)).verify()
            Path(dst).write_bytes(data)
            return True
        except Exception as e:
            print("下载失败", i + 1, e); time.sleep(3)
    return False
```

## ② R2V 一条成片（minimax/h3）

```python
# 关键点：
#   - content = N 张关键帧（role=reference_image，顺序即 @ImageN 编号）+ 1 条中文时间轴文本
#   - 引用 token 只认 @ImageN；写 @参考图N 模型会无视图片只照文字画（废片根因）
#   - 不写负面清单（H3 无负面分支）
#   - duration = 各镜时值之和取整（≥4）
STYLE = "中国写意水墨速写风格：…（风格句，中文正面描述）"
shots = [("0-2s", "动作过程+运镜，文学化", "关键帧1的CDN URL"),
         ("2-4s", "…", "关键帧2的CDN URL")]                # (时间段, 动作, 图片URL)，按顺序

lines = [STYLE]
for span, act, url in shots:
    img_no = shots.index((span, act, url)) + 1
    lines[-1] += f" @Image{img_no - 0}"                     # 每段末尾挂自己的 @ImageN
    # 实际生成：lines.append(f"{span}：{act} @Image{n}")
text = "\n\n".join(lines) + "\n\n音效：" + snd + "\n配乐：" + mus
params = {"content": [{"type": "image_url", "image_url": {"url": u}, "role": "reference_image"}
                      for _, _, u in shots] + [{"type": "text", "text": text}],
          "resolution": "480p", "duration": 6, "ratio": "3:4"}
r = subprocess.run(["apiz", "generate", "r2v", "--model", "minimax/h3",
                    "--params", json.dumps(params, ensure_ascii=False)], …)
```

自查（提交前 assert）：`@ImageN` 齐全无旧 token、图片 URL 数 = 镜数、时长 = Σ时值、分辨率 480p。

## ③ 轮询与下载（minimax/h3 结果在 result.video_url）

```python
while True:
    d = apiz_tasks_get(tid)
    if d["status"] in ("completed", "failed"):
        break
    time.sleep(10)
url = d["result"]["video_url"]                               # 注意字段名是 video_url
Path("成片.mp4").write_bytes(urllib.request.urlopen(url, timeout=300).read())
```

## ④ 剪辑 / GIF（ffmpeg）

```bash
# 按节奏曲线截取各镜（避开开头起势与结尾定格），硬切拼接，保留音效
ffmpeg -y -i clip1.mp4 -i clip2.mp4 -filter_complex \
  "[0:v]trim=1.2:3.2,setpts=PTS-STARTPTS[v0];[0:a]atrim=1.2:3.2,asetpts=PTS-STARTPTS[a0];…\
   [v0][a0][v1][a1]concat=n=2:v=1:a=1" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac 成片.mp4

# GIF（palette 两遍法，12fps 限宽 432）
ffmpeg -y -i 成片.mp4 -vf "fps=12,scale=432:-2:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4" 成片.gif
```

## ⑤ 提交前自查清单（每条视频任务）

- [ ] `@ImageN` 逐段齐全，无 `@参考图N` 残留
- [ ] 图片 URL 数 = 镜数，顺序 = 时间轴顺序
- [ ] duration = Σ各镜时值（取整，≥4），分辨率 480p（低档）
- [ ] 无负面词，风格句正面描述
- [ ] 文学化：每段有感官细节/比喻/声势，不是动作清单
- [ ] 人物参考：有人物的镜挂参考（显式角色图或第一张关键帧链），空镜不挂
