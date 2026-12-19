"""Automated half of the review checklist. The visual half (scenes match narration, character consistency,
nothing scary) is done by Claude looking at review/frames.png, see CLAUDE.md.

  python3 -m engine.review <video_dir>        # writes review/auto_review.json and review/frames.png
  python3 -m engine.review <video_dir> --status '["visual issue", ...]'   # merges visual issues -> status.json
"""
import argparse, json, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.kit import font  # noqa: E402
from engine.log import log  # noqa: E402
from engine.build import align, rms_frames, script_words, speech_span  # noqa: E402  (caption timing helpers)

# Voice check. Captions always show the script text, so Whisper is only an audio-health hint: a scene's voice "may be
# cut off" when its speech is far too short for its narration (< CUT_SHARE of the expected length), or when Whisper
# heard under HEARD_SHARE of the words AND the speech is short too (< SHORT_SHARE). Expected length: ~2.0 words/s at
# rate -3% (as in CLAUDE.md), scaled with the scene's rate.
CUT_SHARE, SHORT_SHARE, HEARD_SHARE = 0.60, 0.75, 0.50


def words_per_second(rate):
    m = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)\s*%\s*", str(rate))
    return 2.0 * (100 + (float(m.group(1)) if m else -3.0)) / 97


def probe(path, *args):
    return subprocess.run(["ffprobe", "-v", "error", *args, path], capture_output=True, text=True).stdout.strip()


def speech_checks(script, tl, rms, captions, whisper, timing):
    """Per scene: voice not cut off, first caption within 0.25 s of the speech onset, >= 0.3 s of quiet before the cut.
    rms: rms_frames() of the voice track; captions / whisper: [[start, end, word, scene id]] (whisper may be None);
    timing: .work/caption_timing.json. -> (issues, one facts row per scene)"""
    issues, rows = [], []
    for sc, t in zip(script["scenes"], tl):
        sid, ws = sc["id"], [w for w in captions if w[3] == sc["id"]]
        span = speech_span(rms, t["start"], t["start"] + t["dur"])
        onset, off = span if span else (None, None)
        words = script_words(sc["narration"])
        expected = len(words) / words_per_second(sc.get("rate", script.get("rate", "-3%")))
        speech = off - onset + 0.02 if span else 0.0
        share = speech / expected if expected else 1.0
        heard = None
        if whisper is not None and words:
            heard = sum(f is not None for f in align(words, [(a, b, x) for a, b, x, g in whisper if g == sid])) / len(words)
        row = dict(id=sid, caption_timing=timing.get(str(sid), {}).get("method"), speech_s=round(speech, 2),
                   expected_s=round(expected, 2), speech_share=round(share, 2),
                   whisper_heard=None if heard is None else round(heard, 2), onset=onset,
                   first_caption=ws[0][0] if ws else None, tail_margin=round(t["start"] + t["dur"] - off, 2) if off else None)
        rows.append(row)
        if not ws:
            issues.append(f"scene {sid}: no captions")
        # a fast voice (e.g. the horror narrator) speaks in less time than the kids-pace estimate: when Whisper heard
        # (nearly) every word the voice is complete, so a short span alone is no longer a cut-off
        # STORY_ADVENTURE speaks fast on purpose (tightened pauses): 6 of 7 words heard is a complete line there
        whole = heard is not None and heard >= (0.75 if (script.get("template") or "").upper() == "STORY_ADVENTURE" else 0.9)
        if (share < CUT_SHARE and not whole) or (heard is not None and heard < HEARD_SHARE and share < SHORT_SHARE):
            issues.append(f"scene {sid}: voice may be cut off ({speech:.1f}s of speech for {len(words)} words, expected "
                          f"~{expected:.1f}s" + (f"; Whisper heard {heard:.0%} of them" if heard is not None else "") + ")")
        if onset is not None and ws and abs(ws[0][0] - onset) > 0.25:
            issues.append(f"scene {sid}: caption starts {ws[0][0] - onset:+.2f}s off the speech")
        min_tail = 0.18 if (script.get("template") or "").upper() == "STORY_ADVENTURE" else 0.3   # tight pacing there
        if row["tail_margin"] is not None and row["tail_margin"] < min_tail:
            issues.append(f"scene {sid}: speech may be cut off (ends {row['tail_margin']}s before cut)")
    return issues, rows


def cue_cut_issues(video_dir, tl):
    """No caption cue in captions.srt may run across a scene cut."""
    cuts = [t["start"] + t["dur"] for t in tl][:-1]
    def sec(x): h, m, r = x.split(":"); s, ms = r.split(","); return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    out = []
    for line in open(os.path.join(video_dir, "captions.srt")):
        if "-->" in line:
            a_, b_ = [sec(x.strip()) for x in line.split("-->")]
            if any(a_ < c < b_ for c in cuts): out.append(f"caption {line.strip()} crosses a scene cut")
    return out


def run(video_dir):
    script = json.load(open(os.path.join(video_dir, "src", "script.json")))
    work = os.path.join(video_dir, ".work"); rv = os.path.join(video_dir, "review"); os.makedirs(rv, exist_ok=True)
    final = os.path.join(video_dir, "final.mp4")
    tl = json.load(open(os.path.join(work, "timeline.json")))
    captions = json.load(open(os.path.join(work, "words.json")))  # caption words: the script's text, timed
    wp, tp = os.path.join(work, "whisper_words.json"), os.path.join(work, "caption_timing.json")
    whisper = json.load(open(wp))["words"] if os.path.exists(wp) else None
    timing = json.load(open(tp)) if os.path.exists(tp) else {}
    issues, facts = [], {}

    # length: must be MEASURED (ffprobe); a video whose length can't be read never passes
    raw = probe(final, "-show_entries", "format=duration", "-of", "csv=p=0") if os.path.exists(final) else ""
    try:
        dur = float(raw)
    except ValueError:
        dur = None
    if dur is None or not dur > 0:
        issues.append(f"length could not be measured (ffprobe gave {raw!r} for final.mp4): not verified")
        dur = 0.0
    # format: always 1080p, 24 fps, H.264 video + AAC audio (never lowered to save time); Shorts 1080x1920 (9:16)
    from engine.kit import FPS
    from engine import shorts
    OUT_W, OUT_H = shorts.out_size(script)
    v = probe(final, "-select_streams", "v:0", "-show_entries", "stream=codec_name,width,height,r_frame_rate", "-of", "csv=p=0").split(",")
    a_codec = probe(final, "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0")
    facts["format"] = dict(video=v, audio=a_codec)
    if len(v) < 4 or v[1:3] != [str(OUT_W), str(OUT_H)] or v[3] != f"{FPS}/1":
        kind = "Short is not 1080x1920 vertical" if OUT_H > OUT_W else "video is not 1080p"
        issues.append(f"{kind} (got {'x'.join(v[1:3])} at {v[3] if len(v) > 3 else '?'} fps, want {OUT_W}x{OUT_H} at {FPS} fps)")
    if v[0] != "h264" or a_codec != "aac":
        issues.append(f"video codecs are {v[0]}/{a_codec}, want h264/aac")
    lo, hi = script.get("duration_range", [55, 75]); facts["seconds"] = round(dur, 2) if dur else None
    if dur and not lo <= dur <= hi:
        issues.append(f"length {dur:.1f}s outside {lo}-{hi}s: shorten/lengthen narration")

    # audio level / clipping
    vd = subprocess.run(["ffmpeg", "-i", final, "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    mean = float(re.search(r"mean_volume: (-?[\d.]+)", vd).group(1)); peak = float(re.search(r"max_volume: (-?[\d.]+)", vd).group(1))
    facts.update(mean_db=mean, peak_db=peak)
    if peak > -0.3: issues.append(f"audio clipping (peak {peak} dB)")
    if not -26 <= mean <= -12: issues.append(f"audio level {mean} dB mean is too quiet/loud")
    if is_horror(script):
        issues += horror_issues(video_dir, script, final, facts)

    # per scene: voice not cut off (Whisper only as a hint), first caption on the speech onset, tail before the cut
    with wave.open(os.path.join(work, "voice.wav")) as wf:
        a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16) / 32768
    scene_issues, facts["scenes"] = speech_checks(script, tl, rms_frames(a), captions, whisper, timing)
    issues += scene_issues
    facts["caption_timing"] = {k: v.get("method") for k, v in timing.items()}

    # no caption spans a scene cut
    issues += cue_cut_issues(video_dir, tl)

    # renderer: a Blender video must not silently contain 2D fallback scenes (mixed styles)
    rp = os.path.join(work, "render_report.json")
    if os.path.exists(rp):
        rep = json.load(open(rp)); facts["renderer"] = rep
        if rep.get("renderer") == "blender":
            for sid, how in rep["scenes"].items():
                if how != "blender":
                    issues.append(f"scene {sid} rendered in 2D ({how})")

    # style guide (docs/style-guide.md): hook title, format, series, caption, banned rules, STORY_ADVENTURE shape,
    # kid-safe frames (engine/style_check.py); the vision look at the frames runs once, in status()
    from engine import style_check
    style_issues, facts["style"] = style_check.run(video_dir, script, tl, final)
    issues += style_issues
    # kids STORY_ADVENTURE: show, don't tell, checked on the finished frames of every scene (Sonnet), each build
    # round, so FIX gets the findings (review/scene_vision.json keeps them for the report)
    if script.get("channel") in style_check.KIDS_CHANNELS and (script.get("template") or "").upper() == "STORY_ADVENTURE":
        try:
            svi, svf = style_check.scene_vision_check(video_dir, script)
        except Exception as e:
            svi, svf = [f"scene vision: the check crashed ({type(e).__name__}: {e})"], dict(ran=False)
        issues += svi
        facts["style"]["scene_vision"] = svf
        facts["style"].setdefault("checks", {})["scene_vision"] = "fail" if svi else ("pass" if svf.get("ran") else "not run")

    # frames sheet for the visual review: mid-speech frame of every scene, captions included.
    # frames.png (<= 1000 px wide) is what Claude reads; frames_full.png keeps 640x360 tiles for people.
    shots = []
    for sc, t in zip(script["scenes"], tl):
        ts = (t["vstart"] + t["vend"]) / 2; out = os.path.join(rv, f"_f{sc['id']}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", final, "-frames:v", "1", out], check=True)
        shots.append((sc, Image.open(out).convert("RGB"))); os.remove(out)
    from PIL import ImageFont
    from engine.kit import FONT
    cols = 2; rows = (len(shots) + 1) // 2
    portrait = OUT_H > OUT_W
    if portrait:
        cols = 4; rows = (len(shots) + 3) // 4
    for tw, bar, fpx, chars, name in (((360, 26, 14, 40, "frames_full.png"), (250, 22, 11, 36, "frames.png")) if portrait
                                      else ((640, 26, 16, 70, "frames_full.png"), (500, 22, 13, 74, "frames.png"))):
        th = tw * 16 // 9 if portrait else tw * 9 // 16; f = ImageFont.truetype(FONT, fpx)
        sheet = Image.new("RGB", (tw * cols, th * rows), "white")
        for k, (sc, im) in enumerate(shots):
            tile = im.resize((tw, th), Image.LANCZOS); d = ImageDraw.Draw(tile)
            d.rectangle([0, 0, tw, bar], fill=(0, 0, 0))
            d.text((5, (bar - fpx) // 2), f"S{sc['id']}: {sc['narration'][:chars]}", font=f, fill=(255, 255, 255))
            sheet.paste(tile, ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(rv, name))

    json.dump(dict(issues=issues, facts=facts), open(os.path.join(rv, "auto_review.json"), "w"), indent=1)
    log("review", "auto", video=video_dir, seconds=facts.get("seconds"), issues=issues, caption_timing=facts["caption_timing"])
    print(json.dumps(dict(auto_issues=issues, seconds=facts["seconds"], caption_timing=facts["caption_timing"],
                          frames=os.path.join(rv, "frames.png")), indent=1))
    return issues


# ---------------------------------------------------------------- horror safety checks
FLASH_DY = 20          # a luminance jump of >= 20/255 between two frames counts as one transition
MAX_FLASHES = 3        # per second (a flash = a pair of opposite transitions): never strobe


def is_horror(script):
    return script.get("format") == "horror" or (script.get("music") or {}).get("style") == "horror"


def flicker_rate(path, w=32, h=18):
    """Max flashes in any 1-second window: mean luma of each frame (tiny grey frames), opposite jumps >= FLASH_DY."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.uint8).reshape(-1, w * h).mean(axis=1)
    d = np.diff(y)
    tr = [(i, np.sign(v)) for i, v in enumerate(d) if abs(v) >= FLASH_DY]
    fps = 24
    best = 0.0
    for k, (i, _) in enumerate(tr):
        win = [x for x in tr[k:] if x[0] - i < fps]
        flips = sum(1 for a, b in zip(win, win[1:]) if a[1] != b[1]) + (1 if win else 0)
        best = max(best, flips / 2)
    return best, len(tr)


def peak_db(path):
    vd = subprocess.run(["ffmpeg", "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True,
                        text=True).stderr
    m = re.search(r"max_volume: (-?[\d.]+)", vd)
    return float(m.group(1)) if m else 0.0


def horror_issues(video_dir, script, final, facts):
    """Peak <= -1 dB, no strobing (<= 3 flashes/s), known SFX, and the vertical teaser Short (1080x1920, length)."""
    from engine import horror_audio as HA
    out = []
    lim = script.get("audio_peak_db", HA.PEAK_DB)
    pk = facts.get("peak_db", peak_db(final))
    if pk > lim:
        out.append(f"audio peak {pk} dB is above {lim} dB (horror limit)")
    fl, ntr = flicker_rate(final)
    facts["flicker"] = dict(max_flashes_per_s=fl, transitions=ntr)
    cap = script.get("max_flickers_per_s", MAX_FLASHES)
    if fl > cap:
        out.append(f"light flicker {fl:g} flashes/s somewhere in the video (max {cap}): slow the flicker down")
    for sc in script.get("scenes", []) + (script.get("short") or {}).get("scenes", []):
        for e in sc.get("sfx") or []:
            nm = e if isinstance(e, str) else e.get("name")
            if nm not in HA.SFX_NAMES:
                out.append(f"scene {sc.get('id', sc.get('from'))}: unknown sfx '{nm}' (use {', '.join(HA.SFX_NAMES)})")
    sh = script.get("short") or {}
    if sh.get("scenes"):
        tp = os.path.join(video_dir, "shorts", "teaser.mp4")
        if not os.path.exists(tp):
            out.append("teaser Short missing (shorts/teaser.mp4)")
        else:
            v = probe(tp, "-select_streams", "v:0", "-show_entries", "stream=codec_name,width,height,r_frame_rate",
                      "-of", "csv=p=0").split(",")
            d = float(probe(tp, "-show_entries", "format=duration", "-of", "csv=p=0") or 0)
            lo, hi = sh.get("duration_range", [40, 55])
            facts["teaser"] = dict(format=v, seconds=round(d, 2))
            if len(v) < 4 or v[1:3] != ["1080", "1920"] or v[3] != "24/1" or v[0] != "h264":
                out.append(f"teaser is not 1080x1920 H.264 24 fps (got {v})")
            if not lo <= d <= hi:
                out.append(f"teaser length {d:.1f}s outside {lo}-{hi}s: shorten/lengthen the teaser narration")
            tpk = peak_db(tp)
            if tpk > lim:
                out.append(f"teaser audio peak {tpk} dB is above {lim} dB")
            tfl, _ = flicker_rate(tp)
            if tfl > cap:
                out.append(f"teaser flicker {tfl:g} flashes/s (max {cap})")
    elif script.get("format") == "horror":
        pp = os.path.join(video_dir, "src", "plan.json")
        want = json.load(open(pp)).get("teaser", True) if os.path.exists(pp) else True
        if want:
            out.append("no teaser Short: script.json needs \"short\": {\"scenes\": [...]}")
    return out


def status(video_dir, visual_issues):
    """status.json: ok + issues (automated review + CREATE/FIX's own) + what the style guide asks to record: format,
    series, scene_count (+ locations, shots, hook title, caption) and which style checks ran. Kids channels also get
    the independent look at every scene's frame (kid-safe suspense rules) here, once per video."""
    ar = json.load(open(os.path.join(video_dir, "review", "auto_review.json")))
    auto = ar["issues"]
    sty = dict((ar.get("facts") or {}).get("style") or {})
    issues = auto + visual_issues
    try:
        script = json.load(open(os.path.join(video_dir, "src", "script.json")))
    except (OSError, ValueError):
        script = {}
    from engine import style_check
    if not sty:     # an older auto_review.json without the style block: run the checks now
        tp = os.path.join(video_dir, ".work", "timeline.json")
        si, sty = style_check.run(video_dir, script, json.load(open(tp)) if os.path.exists(tp) else [],
                                  os.path.join(video_dir, "final.mp4"))
        issues += si
    checks = dict(sty.get("checks") or {})
    if script.get("channel") in style_check.KIDS_CHANNELS:
        vi, vf = style_check.vision_check(video_dir)
        checks["kid_safe_frames_vision"] = "fail" if vi else ("pass" if vf.get("ran") else "not run")
        issues += vi
        sty["frame_vision"] = vf
        # the per-scene vision check ran in run() (its issues are in auto_review.json); run it now only if it did not
        if (script.get("template") or "").upper() == "STORY_ADVENTURE" and not (sty.get("scene_vision") or {}).get("ran"):
            svi, svf = style_check.scene_vision_check(video_dir, script)
            checks["scene_vision"] = "fail" if svi else ("pass" if svf.get("ran") else "not run")
            issues += svi
            sty["scene_vision"] = svf
    length = (ar.get("facts") or {}).get("seconds")
    if not length:      # belt and braces: status.json can never say ok without a measured length
        issues.append("length was not measured (auto_review.json has no seconds): not verified")
    st = {"ok": not issues, "issues": issues, "length_s": length,
          "format": sty.get("format"), "series": sty.get("series"), "scene_count": sty.get("scene_count"),
          "locations": sty.get("locations"), "shots": sty.get("shots"), "longest_shot_s": sty.get("longest_shot_s"),
          "mystery_type": sty.get("mystery_type"), "pauses_over_1s": sty.get("pauses_over_1s"),
          "hook_title": sty.get("hook_title"), "caption": sty.get("caption"),
          "style_checks": checks, "style_check_failures": [k for k, v in checks.items() if v == "fail"],
          "frame_vision": sty.get("frame_vision"), "scene_vision": sty.get("scene_vision"),
          "loudness": (sty.get("loudness") or None), "framing": (sty.get("framing") or {}).get("ran"),
          "resolution": (sty.get("vertical") or {}).get("size") if isinstance(sty.get("vertical"), dict) else None}
    pp = os.path.join(video_dir, ".work", "precheck.json")
    if os.path.exists(pp):      # staging precheck (engine/build.py): what Blender fixed before rendering
        try:
            st["staging_precheck"] = json.load(open(pp))
        except (OSError, ValueError):
            pass
    gp = os.path.join(video_dir, "review", "script_gate.json")
    if os.path.exists(gp):      # the script stage (engine/script_gate.py): similarity to the channel's last 10 videos
        try:
            st["similarity"] = json.load(open(gp)).get("similarity")
        except (OSError, ValueError):
            pass
    json.dump(st, open(os.path.join(video_dir, "status.json"), "w"), indent=1, ensure_ascii=False)
    log("review", "status", video=video_dir, ok=not issues, issues=issues, format=st["format"], series=st["series"],
        scene_count=st["scene_count"], style_checks=checks)
    print(open(os.path.join(video_dir, "status.json")).read())


def is_news(video_dir):
    try:
        return json.load(open(os.path.join(video_dir, "src", "script.json"))).get("format") == "news"
    except (OSError, ValueError):
        return False


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video_dir"); ap.add_argument("--status")
    a = ap.parse_args(); vd = os.path.abspath(a.video_dir)
    if is_news(vd):   # news runs (roundup + Shorts, Premiere/FFmpeg edit): engine/news_review.py
        from engine import news_review
        news_review.status(vd, json.loads(a.status)) if a.status is not None else news_review.run(vd)
    else:
        status(vd, json.loads(a.status)) if a.status is not None else run(vd)
