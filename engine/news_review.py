"""Automated review of a news run (roundup + Shorts). Called by engine/news_build.py after the edit.

    python3 -m engine.review <video_dir>            # dispatches here for news runs (script.json "format": "news")

review/auto_review.json:
  issues  CONTENT problems a FIX round can solve in src/script.json: facts not in the sources, structure (missing
          reveal, recap quiz, Shorts shape), timing (hook too slow, > 25 s without a participation beat, Shorts reveal
          after ~70 %), length outside the range
  notes   problems Claude can't fix, reported in status.json: built by the FFmpeg backup (Premiere failed), not
          1920x1080 / 1080x1920 24 fps H.264/AAC, audio level, captions missing
  facts   per video: renderer, size, fps, seconds, audio levels, caption cues, timings
review/frames.png: one frame per beat of every video (title bar: video, beat, narration).
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import news_check as NC  # noqa: E402
from engine.log import log  # noqa: E402


def probe(path, *args):
    return subprocess.run(["ffprobe", "-v", "error", *args, path], capture_output=True, text=True).stdout.strip()


def video_facts(path):
    v = probe(path, "-select_streams", "v:0", "-show_entries", "stream=codec_name,width,height,r_frame_rate", "-of",
              "csv=p=0").split(",")
    a = probe(path, "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0")
    dur = float(probe(path, "-show_entries", "format=duration", "-of", "csv=p=0") or 0)
    vd = subprocess.run(["ffmpeg", "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True,
                        text=True).stderr
    mean = re.search(r"mean_volume: (-?[\d.]+)", vd); peak = re.search(r"max_volume: (-?[\d.]+)", vd)
    return dict(codec=v[0] if v else None, width=int(v[1]) if len(v) > 2 else 0, height=int(v[2]) if len(v) > 2 else 0,
                fps=v[3] if len(v) > 3 else None, audio=a, seconds=round(dur, 2),
                mean_db=float(mean.group(1)) if mean else None, peak_db=float(peak.group(1)) if peak else None)


def srt_cues(path):
    if not os.path.exists(path):
        return 0
    return sum(1 for line in open(path) if "-->" in line)


def frames_sheet(video_dir, script, vids):
    from PIL import Image, ImageDraw, ImageFont
    from engine.news_gfx import F_BOLD
    rv = os.path.join(video_dir, "review"); tiles = []
    for vid in vids:
        tp = os.path.join(video_dir, ".work", f"{vid}_timeline.json")
        out = os.path.join(video_dir, "final.mp4" if vid == "roundup" else os.path.join("shorts", f"{vid}.mp4"))
        if not (os.path.exists(tp) and os.path.exists(out)):
            continue
        tl = json.load(open(tp))
        beats = script["roundup"]["beats"] if vid == "roundup" else script["shorts"][int(vid.split("_")[1]) - 1]["beats"]
        for k, (b, T) in enumerate(zip(beats, tl["beats"])):
            t = T["start"] + ((T["r0"] + 1.0) if T.get("r0") is not None else max(0.5, min(T["dur"] - 0.3, T["q1"] * 0.7)))
            p = os.path.join(rv, f"_f_{vid}_{k}.png")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", out, "-frames:v", "1", p])
            if os.path.exists(p):
                tiles.append((vid, k + 1, b, Image.open(p).convert("RGB"))); os.remove(p)
    if not tiles:
        return None
    sheets = []
    for land, cols, tw in ((True, 3, 333), (False, 6, 166)):
        group = [t for t in tiles if (t[3].width > t[3].height) == land]
        if not group:
            continue
        th = int(tw * group[0][3].height / group[0][3].width); f = ImageFont.truetype(F_BOLD, 10)
        rows = (len(group) + cols - 1) // cols
        sh = Image.new("RGB", (tw * cols, (th + 26) * rows), "white"); d = ImageDraw.Draw(sh)
        for i, (vid, k, b, im) in enumerate(group):
            x, y = (i % cols) * tw, (i // cols) * (th + 26)
            sh.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 26))
            d.rectangle([x, y, x + tw, y + 25], fill=(0, 0, 0))
            lab = f"{vid.replace('roundup', 'R').replace('short_', 'S')}.{k} {b['type']}: {b.get('narration', '')}"
            d.text((x + 3, y + 1), lab[:62], font=f, fill="white"); d.text((x + 3, y + 13), lab[62:124], font=f, fill="white")
        sheets.append(sh)
    W = max(s.width for s in sheets); H = sum(s.height for s in sheets)
    out = Image.new("RGB", (W, H), "white"); y = 0
    for s in sheets:
        out.paste(s, (0, y)); y += s.height
    out.save(os.path.join(rv, "frames.png"))
    return os.path.join(rv, "frames.png")


def run(video_dir, only=None):
    from engine.news_build import load, videos_of
    script, ch, by_id = load(video_dir)
    rv = os.path.join(video_dir, "review"); os.makedirs(rv, exist_ok=True)
    rp = os.path.join(video_dir, ".work", "render_report.json")
    report = json.load(open(rp)) if os.path.exists(rp) else {}
    issues = (NC.structure_issues(script, tuple(ch.get("stories", [3, 5])), ch.get("plan"))
              + NC.fact_issues(script, by_id) + NC.update_issues(script, by_id))
    from engine import style_check     # docs/style-guide.md: template, series, hook, caption, banned rules
    style_issues, style_facts = style_check.run(video_dir, script, [], news=True)
    issues += style_issues
    notes, facts, built = [], {}, []
    for vid, beats, cfg in videos_of(script, ch):
        if not beats:          # e.g. a Shorts-only run has no roundup
            continue
        out = os.path.join(video_dir, "final.mp4" if vid == "roundup" else os.path.join("shorts", f"{vid}.mp4"))
        tp = os.path.join(video_dir, ".work", f"{vid}_timeline.json")
        if not os.path.exists(out) or not os.path.exists(tp):
            if not only:
                notes.append(f"{vid}: not built")
            continue
        built.append(vid)
        tl = json.load(open(tp))
        f = video_facts(out)
        f["renderer"] = report.get(vid, {}).get("renderer", "?")
        f["renderer_reason"] = report.get(vid, {}).get("reason")
        f["edit_seconds"] = report.get(vid, {}).get("edit_seconds")
        srt = os.path.join(video_dir, "captions.srt" if vid == "roundup" else os.path.join("shorts", f"{vid}.srt"))
        f["caption_cues"] = srt_cues(srt)
        facts[vid] = f
        want = (cfg["width"], cfg["height"])
        if (f["width"], f["height"]) != want or f["fps"] != f"{cfg['fps']}/1":
            notes.append(f"{vid}: video is {f['width']}x{f['height']} at {f['fps']} fps, want {want[0]}x{want[1]} at "
                         f"{cfg['fps']} fps")
        if f["codec"] != "h264" or f["audio"] != "aac":
            notes.append(f"{vid}: codecs {f['codec']}/{f['audio']}, want h264/aac")
        if f["peak_db"] is not None and f["peak_db"] > -0.3:
            notes.append(f"{vid}: audio clipping (peak {f['peak_db']} dB)")
        if f["mean_db"] is not None and not -26 <= f["mean_db"] <= -12:
            notes.append(f"{vid}: audio level {f['mean_db']} dB mean is too quiet/loud")
        from engine import loudness   # one level for every channel
        li, lm = loudness.check(out)
        f.update(lufs=lm.get("lufs"), true_peak=lm.get("true_peak"))
        notes += [f"{vid}: {x}" for x in li]
        if f["caption_cues"] == 0:
            notes.append(f"{vid}: no captions")
        if f["renderer"] != "premiere":
            notes.append(f"{vid}: built by the FFmpeg BACKUP, not Premiere ({f['renderer_reason']})")
        issues += NC.timing_issues(vid, beats, tl["beats"], cfg["duration"], short=cfg["kind"] == "short")
        if abs(f["seconds"] - tl["total"]) > 0.5:
            notes.append(f"{vid}: file is {f['seconds']}s, timeline {tl['total']}s (edit cut something off?)")
    try:
        fr = frames_sheet(video_dir, script, built)
    except Exception as e:  # the sheet is for people/FIX only
        fr = None; notes.append(f"frames sheet failed: {e}")
    if only:   # a partial rebuild keeps the other videos' earlier review facts
        old = os.path.join(rv, "auto_review.json")
        if os.path.exists(old):
            prev = json.load(open(old))
            for k, v in prev.get("facts", {}).items():
                facts.setdefault(k, v)
            notes += [n for n in prev.get("notes", []) if n.split(":")[0] not in built and n.split(":")[0] in prev.get("facts", {})]
    res = dict(issues=list(dict.fromkeys(issues)), notes=list(dict.fromkeys(notes)), facts=facts, style=style_facts,
               frames=os.path.relpath(fr, ROOT) if fr else None)
    json.dump(res, open(os.path.join(rv, "auto_review.json"), "w"), indent=1, ensure_ascii=False)
    log("review", "news-auto", video=video_dir, issues=res["issues"], notes=res["notes"],
        renderers={k: v["renderer"] for k, v in facts.items()})
    print(json.dumps(dict(issues=res["issues"], notes=res["notes"],
                          videos={k: f"{v['width']}x{v['height']} {v['seconds']}s {v['renderer']}" for k, v in facts.items()}),
                     indent=1, ensure_ascii=False))
    return res


def status(video_dir, visual_issues):
    auto = json.load(open(os.path.join(video_dir, "review", "auto_review.json")))
    issues = auto["issues"] + auto.get("notes", []) + visual_issues
    renderers = {k: v.get("renderer") for k, v in auto.get("facts", {}).items()}
    gp = os.path.join(video_dir, "review", "gate.json")
    sty = auto.get("style") or {}
    st = {"ok": not issues, "issues": issues, "renderers": renderers, "format": sty.get("format"),
          "series": sty.get("series"), "scene_count": sty.get("scene_count"), "hook_title": sty.get("hook_title"),
          "caption": sty.get("caption"), "style_checks": sty.get("checks", {}),
          "style_check_failures": [k for k, v in (sty.get("checks") or {}).items() if v == "fail"]}
    if os.path.exists(gp):      # verification gate (engine/news_verify.py): verified per video + reasons
        g = json.load(open(gp))
        st["videos"] = {v: dict(verified=x["verified"], reasons=x["reasons"], warnings=x["warnings"], editor=x["editor"])
                        for v, x in g["videos"].items()}
        st["verified"] = sorted(v for v, x in g["videos"].items() if x["verified"])
        st["needs_review"] = sorted(v for v, x in g["videos"].items() if not x["verified"])
        st["ok"] = not st["needs_review"]
        st["verify_cost_usd"] = g.get("verify_cost_usd", 0.0)
    json.dump(st, open(os.path.join(video_dir, "status.json"), "w"), indent=1)
    log("review", "status", video=video_dir, ok=not issues, issues=issues, renderers=renderers)
    print(json.dumps(st, indent=1))
    return st
