# -*- coding: utf-8 -*-
"""video_pipeline.py — 风格视频成片流水线（关键帧法 + H3 FL2VA + ffmpeg 拼接）。

用法:
    python video_pipeline.py <episode.json> plan                    # 打印方案与总价（不花钱）
    python video_pipeline.py <episode.json> balance                 # 查 apiz 余额
    python video_pipeline.py <episode.json> keyframes [--only a,b] [--yes]
    python video_pipeline.py <episode.json> clips [--only a,b] [--test <clip-id>] [--yes]
    python video_pipeline.py <episode.json> splice [--out <路径>]

铁律：所有花钱命令不带 --yes 时只打印方案。每个付费阶段的产物必须交用户亲自过目。
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image

IMAGE_MODEL = "apiz/gpt-image-2.6-flare"
VIDEO_MODEL = "minimax/h3"
PRICE_IMAGE = 15          # 2.6 flare low 3:4 1K 实测
PRICE_CLIP = 55           # h3 480p 4s = 48 用量 + 7 Context 实测
STYLE_SENTENCE = ("2D-animated, loose Chinese xieyi ink-wash gesture-sketch style: figures built from flat ink slabs "
                  "and hair-thin unbroken arcs, pale warm-grey paper with vast empty margins, almost monochrome with "
                  "one small vermilion accent, each detail takes at most two or three strokes.")
FL2VA_LINE = ("How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the "
              "0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the {end:.2f}-second mark "
              "of the target video.")


def die(msg):
    sys.exit("video_pipeline: " + msg)


def run(cmd, timeout=120):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return r.stdout, r.stderr


def api_json(text):
    """CLI 输出可能带非 JSON 前缀行，取第一个 { 之后的部分。"""
    i = text.find("{")
    if i < 0:
        raise ValueError("no JSON: " + text[:150])
    return json.loads(text[i:])


def apiz_json(args, timeout=120):
    out, err = run(["apiz"] + args, timeout=timeout)
    try:
        return api_json(out)
    except Exception:
        raise RuntimeError((out[:200] + " | " + err[:200]).strip())


class Episode:
    def __init__(self, path):
        self.path = Path(path).resolve()
        d = json.loads(self.path.read_text(encoding="utf-8-sig"))
        self.d = d
        self.dir = self.path.parent
        self.style = d.get("style") or {}
        for key in ("anchor_cn", "style_ref"):
            if not self.style.get(key):
                die("episode.json 缺少 style.%s" % key)
        self.kfs = {k["id"]: k for k in d.get("keyframes") or []}
        self.clips = {c["id"]: c for c in d.get("clips") or []}
        self.edit = {e["clip"]: e.get("take") for e in d.get("edit") or []}
        self.ratio = self.style.get("ratio", "3:4")
        self.vres = self.style.get("video_resolution", "480p")
        self.vratio = self.style.get("video_ratio", self.ratio)
        self.duration = max(4, int(d.get("clip_duration", 4)))
        self.slug = d.get("slug") or self.path.stem
        self.work = self.dir / ("episode-" + self.slug)
        self.work.mkdir(parents=True, exist_ok=True)
        self.urls_file = self.work / "urls.json"

    # ---------- 图片提示词 ----------
    def image_prompt(self, kf):
        neg = "、".join(self.style.get("negative_cn") or []) or ""
        head = ""
        if self.style.get("character_ref"):
            head = "参考图一是画风设定；%s。\n\n" % (self.style.get("character_note") or "参考图二的人物沿用其长相与服饰")
        return head + "【风格锚定段 · 逐字执行】\n%s\n\n【场景段】\n%s\n\n【负面约束】\n%s。" % (
            self.style["anchor_cn"].replace("{ratio}", "%s 构图" % self.ratio), kf["scene"], neg)

    # ---------- 状态 ----------
    def state(self, name):
        f = self.work / ("state-%s.json" % name)
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None

    def save_state(self, name, data):
        (self.work / ("state-%s.json" % name)).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    def url_of(self, kf_id):
        urls = json.loads(self.urls_file.read_text(encoding="utf-8")) if self.urls_file.is_file() else {}
        return urls.get(kf_id)

    def save_url(self, kf_id, url):
        urls = json.loads(self.urls_file.read_text(encoding="utf-8")) if self.urls_file.is_file() else {}
        urls[kf_id] = url
        self.urls_file.write_text(json.dumps(urls, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------- 花费闸门 ----------
    def gate(self, what, total, yes):
        print("方案：%s，预计 %d 积分" % (what, total))
        if not yes:
            die("只是打印方案。确认后加 --yes 重新运行。")

    # ---------- 关键帧 ----------
    def kf_local(self, k):
        """关键帧本地图：优先 keyframes[].path（已有成图），其次工作目录/episode 目录。"""
        p = self.kfs[k].get("path")
        for cand in ([self.dir / p] if p else []) + [self.work / ("kf-%s.png" % k), self.dir / ("kf-%s.png" % k)]:
            if cand.is_file():
                return cand
        return None

    def keyframes(self, only, yes):
        ids = [k for k in self.kfs if not only or k in only.split(",")]
        todo = [k for k in ids if not self.kf_local(k)]
        import shutil
        for k in ids:                                   # 统一归位到工作目录
            src = self.kf_local(k)
            dst = self.work / ("kf-%s.png" % k)
            if src and not dst.is_file():
                shutil.copy(src, dst)
        total = len(todo) * PRICE_IMAGE
        self.gate("生成关键帧 %d 张（%s）" % (len(todo), " ".join(todo)), total, yes)
        for k in todo:
            prompt = self.image_prompt(self.kfs[k])
            params = {"prompt": prompt, "quality": self.style.get("quality", "low"),
                      "aspect_ratio": self.ratio, "size": self.style.get("size", "1K")}
            if self.style.get("style_ref"):
                url = self.url_of("__style_ref__")
                if not url:
                    url = self.upload(self.style["style_ref"])
                    self.save_url("__style_ref__", url)
                refs = [url]
                if self.style.get("character_ref"):
                    curl = self.url_of("__character_ref__")
                    if not curl:
                        curl = self.upload(self.style["character_ref"])
                        self.save_url("__character_ref__", curl)
                    refs.append(curl)
                params["reference_image_urls"] = refs
            out, err = run(["apiz", "generate", k, "--model", IMAGE_MODEL,
                            "--params", json.dumps(params, ensure_ascii=False)], timeout=300)
            try:
                tid = api_json(out)["task_id"]
            except Exception:
                die("关键帧 %s 提交失败：%s" % (k, (out[:150] + err[:150])))
            print("%s 提交 %s" % (k, tid), flush=True)
            data = self.poll(tid)
            imgs = (data.get("result") or {}).get("images") or []
            if data.get("status") == "completed" and imgs:
                (self.work / ("kf-%s.png" % k)).write_bytes(urllib.request.urlopen(imgs[0]["url"], timeout=120).read())
                print("%s 完成" % k, flush=True)
            else:
                die("关键帧 %s 失败：%s" % (k, json.dumps(data, ensure_ascii=False)[:200]))
        print("关键帧齐了：%s —— 交给用户审图后再出视频段。" % " ".join(sorted(p.name for p in self.work.glob("kf-*.png"))))

    # ---------- 上传 ----------
    def upload(self, local):
        out, _ = run(["apiz", "upload", str(local)], timeout=300)
        return api_json(out)["public_url"]

    # ---------- 轮询 ----------
    def poll(self, tid, budget=540):
        for _ in range(budget // 10):
            d = apiz_json(["tasks", "get", tid])
            if d.get("status") in ("completed", "failed"):
                return d
            time.sleep(10)
        return {"status": "timeout"}

    # ---------- 视频段 ----------
    def clip_prompt(self, c):
        end = float(self.duration)
        body = c["prompt"].strip()
        if "Picture 1 opens" not in body:
            body = "Picture 1 opens on the first reference illustration exactly as composed; " + body
        text = FL2VA_LINE.format(end=end) + "\n\nintegrated_multimodal_description: [Shot 1] " + \
            STYLE_SENTENCE + " " + body
        snd, mus = c.get("soundscape") or "N/A", c.get("music") or "N/A"
        return text + "\n\noverall_soundscape: " + snd + "\n\nnon_diegetic_music: " + mus

    def make_clips(self, only, test, yes):
        todo = list(self.clips)
        if test:
            todo = [test]
        elif only:
            todo = [k for k in todo if k in only.split(",")]
        todo = [c for c in todo if not (self.work / ("clip-%s.mp4" % c)).is_file()]
        self.gate("生成视频段 %d 段（%s）" % (len(todo), " ".join(todo)), len(todo) * PRICE_CLIP, yes)
        for cid in todo:
            c = self.clips[cid]
            for side in ("first", "last"):
                kid = c[side]
                if not (self.work / ("kf-%s.png" % kid)).is_file():
                    die("clip %s 的关键帧 %s 不在工作目录，先跑 keyframes" % (cid, kid))
            content, roles = [], ["first_frame", "last_frame"]
            for side in ("first", "last"):
                kid = c[side]
                url = self.url_of(kid)
                if not url:
                    url = self.upload(self.work / ("kf-%s.png" % kid))
                    self.save_url(kid, url)
                content.append({"type": "image_url", "image_url": {"url": url}, "role": roles.pop(0)})
            content.append({"type": "text", "text": self.clip_prompt(c)})
            params = {"content": content, "resolution": self.vres, "duration": self.duration, "ratio": self.vratio}
            out, err = run(["apiz", "generate", cid, "--model", VIDEO_MODEL,
                            "--params", json.dumps(params, ensure_ascii=False)], timeout=300)
            try:
                tid = api_json(out)["task_id"]
            except Exception:
                die("clip %s 提交失败：%s" % (cid, (out[:150] + err[:150])))
            print("%s 提交 %s" % (cid, tid), flush=True)
            data = self.poll(tid)
            url = (data.get("result") or {}).get("video_url")
            if data.get("status") == "completed" and url:
                data_bytes = urllib.request.urlopen(url, timeout=300).read()
                (self.work / ("clip-%s.mp4" % cid)).write_bytes(data_bytes)
                print("%s 完成 %s" % (cid, (self.work / ("clip-%s.mp4" % cid))), flush=True)
            else:
                die("clip %s 失败：%s" % (cid, json.dumps(data, ensure_ascii=False)[:200]))
        print("各段完成 —— 每一段都交用户过目，确认后才出下一段/拼接。")

    # ---------- 运动高峰分析 ----------
    def suggest_takes(self):
        """测每段的帧差能量，给出运动最猛的窗口建议（快镜取中段高峰，不取尾段定格）。"""
        import tempfile
        import shutil as sh
        tmp = Path(tempfile.mkdtemp(prefix="vpsuggest"))
        for cid, c in self.clips.items():
            f = self.work / ("clip-%s.mp4" % cid)
            if not f.is_file():
                print("%s: 无文件，跳过" % cid)
                continue
            run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vf", "fps=24,scale=160:-2", str(tmp / ("%s%%04d.png" % cid))], timeout=300)
            import numpy as np
            frames = sorted(tmp.glob("%s*.png" % cid))
            if len(frames) < 6:
                print("%s: 帧太少" % cid)
                continue
            acts = []
            for i in range(1, len(frames)):
                a = np.asarray(Image.open(frames[i - 1]).convert("L"), dtype=float)
                b = np.asarray(Image.open(frames[i]).convert("L"), dtype=float)
                acts.append(np.abs(b - a).mean())
            span = 24 * c.get("seconds", 1.0)          # 目标时值对应的帧数
            best, best_sum = 0, -1
            for s in range(0, max(1, len(acts) - int(span) + 1)):
                w = acts[s:s + int(span)]
                if w and sum(w) > best_sum:
                    best, best_sum = s, sum(w)
            t0, t1 = best / 24, (best + int(span)) / 24
            print("%s 建议截取 %g–%g 秒（该窗口运动能量最高，时值 %gs）" % (cid, round(t0, 2), round(t1, 2), c.get("seconds", 1.0)))
        sh.rmtree(tmp, ignore_errors=True)

    # ---------- R2V 全参考一条成片（默认做法） ----------
    def r2v(self, yes):
        r = self.d.get("r2v") or {}
        shots = r.get("shots") or []
        if not shots:
            die("episode.json 缺少 r2v.shots")
        missing = [s["kf"] for s in shots if s["kf"] not in self.kfs or not (self.work / ("kf-%s.png" % s["kf"])).is_file()]
        if missing:
            die("关键帧缺失（先跑 keyframes）：%s" % " ".join(missing))
        seconds = sum(float(s.get("seconds", 1)) for s in shots)
        extra_imgs = max(0, len(shots) - 5)
        total = int(seconds) * 12 + 7 + extra_imgs * 7
        # 上传关键帧，拿公网 URL
        pics = []
        for s in shots:
            kid = s["kf"]
            url = self.url_of(kid)
            if not url:
                url = self.upload(self.work / ("kf-%s.png" % kid))
                self.save_url(kid, url)
            pics.append(url)
        # 时间轴切点
        cuts, t = [], 0.0
        for s in shots[:-1]:
            t += float(s.get("seconds", 1))
            cuts.append(t)
        # 六段式 R2V 提示词
        defs = []
        for i, s in enumerate(shots, 1):
            defs.append("<Picture %d> is the keyframe of [Shot %d], showing %s." % (i, i, s.get("def") or s.get("action", "")))
        for j, sub in enumerate(r.get("subjects") or [], 1):
            defs.append("<Subject %d> is %s." % (j, sub))
        summary = "[%s] The target video is a %d-shot 2D-animated xieyi ink-wash action sequence of about %.0f seconds; " \
                  "every shot begins on its keyed picture and keeps the subjects fully consistent." % (
                  r.get("task_type", "keyframe completion + reference generation"), len(shots), seconds)
        ret = []
        for i, s in enumerate(shots, 1):
            anchor = "final frame" if i == len(shots) else "first frame"
            ret.append("<Picture %d> ([Shot %d] %s): fully_preserved - %s is retained." % (i, i, anchor, s.get("def") or s.get("action", "")))
        for j, sub in enumerate(r.get("subjects") or [], 1):
            ret.append("<Subject %d> (appears in every shot): fully_preserved - its identity and appearance are retained." % j)
        style = r.get("style_sentence") or STYLE_SENTENCE
        body = ["The target video is " + style[0].lower() + style[1:] if style.startswith("2D") else "The target video is in " + style + "."]
        t = 0.0
        for i, s in enumerate(shots, 1):
            if i == 1:
                body.append("[Shot 1] The shot begins from <Picture 1>: %s" % s["action"])
            else:
                body.append("[Shot %d] At 00:%02d.000, the camera cuts to <Picture %d>: %s" % (i, int(t), i, s["action"]))
            t += float(s.get("seconds", 1))
        tail = body[-1].lower()
        if not any(w in tail for w in ("hold", "still", "settle", "freeze")):
            body[-1] += " The final shot holds this stillness to the end."
        text = ("subject_definitions:\n" + "\n".join(defs) +
                "\n\nsummary:\n" + summary +
                "\n\nretention_analysis:\n" + "\n".join(ret) +
                "\n\ndetailed_description:\n" + "\n".join(body) +
                "\n\noverall_soundscape: " + (r.get("soundscape") or "N/A") +
                "\n\nnon_diegetic_music: " + (r.get("music") or "N/A"))
        params = {"content": [{"type": "image_url", "image_url": {"url": u}, "role": "reference_image"} for u in pics]
                  + [{"type": "text", "text": text}],
                  "resolution": self.vres, "duration": max(4, int(seconds)), "ratio": self.vratio}
        (self.work / "params-r2v.json").write_text(json.dumps(params, ensure_ascii=False), encoding="utf-8")
        self.gate("R2V 一条成片 %d 镜 %.0f 秒" % (len(shots), seconds), total, yes)
        out, err = run(["apiz", "generate", "r2v", "--model", VIDEO_MODEL,
                        "--params", json.dumps(params, ensure_ascii=False)], timeout=300)
        try:
            tid = api_json(out)["task_id"]
        except Exception:
            die("R2V 提交失败：%s" % (out[:150] + err[:150]))
        print("R2V 提交 %s" % tid, flush=True)
        data = self.poll(tid)
        url = (data.get("result") or {}).get("video_url")
        if data.get("status") == "completed" and url:
            data_bytes = urllib.request.urlopen(url, timeout=300).read()
            dst = self.work / "r2v.mp4"
            dst.write_bytes(data_bytes)
            print("R2V 成片 %s" % dst)
        else:
            die("R2V 失败：%s" % json.dumps(data, ensure_ascii=False)[:200])

    # ---------- 拼接 ----------
    def splice(self, out_path):
        try:
            import shutil
            assert shutil.which("ffmpeg"), "ffmpeg 不在 PATH"
        except Exception as e:
            die(str(e))
        inputs, filters, labels = [], [], []
        for i, (cid, take) in enumerate(self.edit.items()):
            f = self.work / ("clip-%s.mp4" % cid)
            if not f.is_file():
                die("缺 clip：%s" % f)
            inputs += ["-i", str(f)]
            a, b = take or (0, float(self.duration))
            filters += ["[%d:v]trim=%g:%g,setpts=PTS-STARTPTS[v%d];" % (i, a, b, i),
                        "[%d:a]atrim=%g:%g,asetpts=PTS-STARTPTS[a%d];" % (i, a, b, i)]
            labels += ["[v%d][a%d]" % (i, i)]
        cmd = ["ffmpeg", "-y", "-v", "error"] + inputs + [
            "-filter_complex", "".join(filters) + "".join(labels) + "concat=n=%d:v=1:a=1" % len(self.edit),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out_path)]
        out, err = run(cmd, timeout=600)
        if out_path.is_file():
            print("成片 %s（%.1f MB）" % (out_path, out_path.stat().st_size / 1048576))
        else:
            die("ffmpeg 失败：" + err[:300])

    # ---------- 其它 ----------
    def balance(self):
        print(json.dumps(apiz_json(["account", "balance"]), ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("command", choices=["plan", "balance", "keyframes", "clips", "r2v", "suggest", "splice"])
    ap.add_argument("--only", help="逗号分隔的 id 列表")
    ap.add_argument("--test", help="clips 子命令：只出这一段做测试")
    ap.add_argument("--yes", action="store_true", help="真正提交（不带只打印方案）")
    ap.add_argument("--out", help="splice 输出路径")
    args = ap.parse_args()
    ep = Episode(args.episode)
    if args.command == "plan":
        kfs = [k for k in ep.kfs if not ep.kf_local(k)]
        clips = [c for c in ep.clips if not (ep.work / ("clip-%s.mp4" % c)).is_file()]
        total = len(kfs) * PRICE_IMAGE + len(clips) * PRICE_CLIP
        print("关键帧待生成 %d 张（%d 积分）：%s" % (len(kfs), len(kfs) * PRICE_IMAGE, " ".join(kfs)))
        print("视频段待生成 %d 段（%d 积分）：%s" % (len(clips), len(clips) * PRICE_CLIP, " ".join(clips)))
        print("每镜成片时值：%s" % json.dumps({c["id"]: ep.edit.get(c["id"]) for c in ep.clips.values()}, ensure_ascii=False))
        print("合计预计 %d 积分。各阶段产物需用户亲自过目后再进入下一步。" % total)
    elif args.command == "balance":
        ep.balance()
    elif args.command == "keyframes":
        ep.keyframes(args.only, args.yes)
    elif args.command == "clips":
        ep.make_clips(args.only, args.test, args.yes)
    elif args.command == "r2v":
        ep.r2v(args.yes)
    elif args.command == "suggest":
        ep.suggest_takes()
    elif args.command == "splice":
        ep.splice(Path(args.out) if args.out else ep.dir / (ep.slug + "_成片.mp4"))


if __name__ == "__main__":
    main()
