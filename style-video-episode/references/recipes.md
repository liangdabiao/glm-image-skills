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
#   - scene 以情绪句开头：每个角色表情单独成句（眼神 + 眉 + 嘴角），从 story 的内心推导；
#     身体动作必须带情绪注解（「咬着牙却在忍哭」）；悲戏禁「笑」字
#   - 有人说话的镜：scene 写明嘴轻启、在说话（台词同步进关键帧）
#   - 人物一致性：每个角色挂他已批准的标准定妆图（有人物的镜每张都挂）；
#     无定妆图才允许链式（上一张当参考），且跑形图不得接入链条。
#     定妆图自带笑意的（如嘴角带笑的悟空定妆图），scene 写「嘴角紧抿、没有笑意」压制
#   - 空镜（person=False）不传任何人物参考，scene 里声明"画面中不出现任何人物"
#   - 通用负面清单（拼在 scene 末尾，按风格增删）：不要字幕、不要手办质感、
#     不要战纹式血污涂脸、不要画面出现剧本外的人物、不要分格框线、不要对话气泡、
#     不要画师签名、不要水印 + 风格自带的负面词
import json, subprocess, urllib.request, time
from pathlib import Path

STYLE_REF_URLS = ["风格参考图 1 的 CDN URL", "风格参考图 2 的 CDN URL"]  # apiz upload 取 public_url，建 urls.json 缓存复用
CHAR_REFS = {                                   # 已批准的标准定妆图，按角色命名
    "孙悟空": "https://cdn.../wukong-定妆.png",
    "紫霞":   "https://cdn.../zixia-定妆.png",
}

def gen_keyframe(kf_id, prompt, chars=()):
    refs = list(STYLE_REF_URLS) + [CHAR_REFS[c] for c in chars]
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
# 关键点（2026-12-07 大话西游两集实测跑通的结构）：
#   - content = N 张关键帧（role=reference_image，顺序即 @ImageN 编号）+ 1 条中文时间轴文本
#   - 每段时间段末尾挂自己的 @ImageN；引用 token 只认 @ImageN，写 @参考图N 或漏写即废片
#   - 有对白的镜：action 句末尾写「，说话人语气开口：“台词”」（H3 原生出人声与口型）
#   - 不写负面清单（H3 无负面分支）；duration = 各镜时值之和取整（≥4）；H3 单段 ≤15 秒，
#     超了拆段生成再拼接，后一段首镜承接前一段末帧的机位与神情
STYLE = "中国老式彩色连环画的装饰画风，水粉平涂配墨线勾边…（风格句，中文正面描述）"
shots = [("0-2.5s", "动作过程 + 运镜，文学化", "关键帧1的CDN URL"),
         ("2.5-5.5s", "…，紫霞咬牙开口：“你拔了我的紫青宝剑。”", "关键帧2的CDN URL")]
total_seconds = 5                               # 各镜时值之和

lines = [STYLE]
for i, (span, act, _url) in enumerate(shots, 1):
    lines.append(f"{span}：{act} @Image{i}")    # 每段末尾挂自己的 @ImageN
text = "\n\n".join(lines) + "\n\n音效：" + snd + "\n配乐：" + mus
# 自查：@Image1..N 逐段齐全且无多余；无 @参考图N 残留；URL 数 = 镜数；时长 = Σ时值 ≤ 15
params = {"content": [{"type": "image_url", "image_url": {"url": u}, "role": "reference_image"}
                      for _, _, u in shots] + [{"type": "text", "text": text}],
          "resolution": "480p", "duration": int(round(total_seconds)), "ratio": "3:4"}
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

- [ ] 余额 ≥ 总价（数量 × 单价）；不足即停，报缺口，等充值或由用户指定平台
- [ ] `@ImageN` 逐段齐全，无 `@参考图N` 残留
- [ ] 图片 URL 数 = 镜数，顺序 = 时间轴顺序
- [ ] duration = Σ各镜时值（取整，≥4，单段 ≤15 秒），分辨率 480p（低档）
- [ ] 无负面词，风格句正面描述
- [ ] 文学化：每段有感官细节/比喻/声势，不是动作清单；身体动作带情绪注解
- [ ] 有台词的镜：台词在关键帧 scene（嘴部状态）与时间轴（说话人 + 语气）两处都有
- [ ] 人物参考：有人物的镜挂该角色已批准的标准定妆图，空镜不挂；悲戏 scene 无「笑」字
