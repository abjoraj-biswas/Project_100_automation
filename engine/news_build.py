"""Build the news videos of one run from <video_dir>/src/script.json (+ the day's stories.json).

  python3 -m engine.news_build <video_dir> --preview          # checks + voice lengths + review/preview.png (fast)
  python3 -m engine.news_build <video_dir>                    # everything: roundup + every Short
  python3 -m engine.news_build <video_dir> --only short_1     # one video (roundup | short_N, comma list)
  python3 -m engine.news_build <video_dir> --editor ffmpeg    # skip Premiere (default auto: Premiere, else FFmpeg)

Per video: edge-tts voice per beat -> timeline (frame-exact) -> captions (.srt, script text timed by the voice
engine's word boundaries) -> music bed ducked under the voice (+ countdown ticks / reveal ding) -> motion graphics
clips (engine/news_gfx.py) -> job.json -> EDIT: Adobe Premiere Pro through the bridge panel (engine/premiere.py),
or, when Premiere is not running / does not answer in time / fails, the FFmpeg backup from the SAME job.json
(engine/ffmpeg_edit.py), logged as "premiere failed -> ffmpeg backup" -> review (engine/news_review.py).

Outputs in <video_dir>: final.mp4 (16:9 roundup), shorts/short_N.mp4 (9:16), captions.srt, shorts/short_N.srt,
premiere/<video>.prproj (open and tweak by hand), premiere/media/<video>/ (clips, voice, music, job.json),
titles.txt, description.txt, tags.txt, pinned_comment.txt, community_post.txt, shorts/short_N_stickers.txt,
review/ (preview.png, frames.png, auto_review.json), .work/ (voice cache).
"""
import argparse, datetime, json, math, os, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import build as B            # noqa: E402  (edge-tts, wav io, caption timing: shared with the kids engine)
from engine import news_gfx as G         # noqa: E402
from engine import news_check as NC      # noqa: E402
from engine.log import log               # noqa: E402

SR = 48000
LEAD, GAP, TAIL, END_TAIL = 0.20, 0.15, 0.40, 1.0
DEFAULT_HOLD = {"guess": 3.0, "recap_quiz": 3.0, "truefalse": 3.0, "number": 3.0, "poll": 1.2, "hot_take": 1.2}
QUIZ_VOICE_TYPES = {"guess", "recap_quiz", "truefalse", "number"}
TRACKS_V = ["BG", "GFX", "CHROME", "CAPTIONS", "FX"]
TRACKS_A = ["VOICE", "MUSIC"]


WIKI_LICENSE = ("Text source: Wikipedia, the free encyclopedia, available under the Creative Commons "
                "Attribution-ShareAlike License (CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/); "
                "our narration summarises it in our own words.")


def load_yaml_channel(channel):
    import yaml
    return yaml.safe_load(open(os.path.join(ROOT, "channels.yaml")))["channels"][channel]


def fq(x, fps):
    """Round seconds to whole frames."""
    return round(x * fps) / fps


# ---------------------------------------------------------------- script + stories
def load(video_dir):
    script = json.load(open(os.path.join(video_dir, "src", "script.json")))
    ch = load_yaml_channel(script.get("channel", "news-daily"))
    own = os.path.join(video_dir, "src", "stories.json")          # this run's frozen candidates (make.py copies them)
    sp = own if os.path.exists(own) else (script.get("stories_file") or os.path.join(
        ROOT, "news", script.get("date", ""), script.get("channel", "news-daily"), "stories.json"))
    pp = os.path.join(video_dir, "src", "plan.json")               # this run's plan: {"roundup": bool, "stories": n}
    ch = dict(ch, plan=json.load(open(pp)) if os.path.exists(pp) else None)
    stories = json.load(open(sp if os.path.isabs(sp) else os.path.join(ROOT, sp)))
    by_id = {s["id"]: s for s in stories["stories"]}
    return script, ch, by_id


def fill_sources(video_dir, script, by_id):
    """script.json stories get their category, region and every source (outlet, url, time) from stories.json."""
    changed = False
    for s in script.get("stories", []):
        st = by_id.get(s.get("id"))
        if not st:
            continue
        want = dict(category=st["category"], region=st["region"],
                    sources=[dict(outlet=x["outlet"], url=x["url"], time=x["time"]) for x in st["sources"]])
        for k, v in want.items():
            if s.get(k) != v:
                s[k] = v; changed = True
    if changed:
        json.dump(script, open(os.path.join(video_dir, "src", "script.json"), "w"), indent=1, ensure_ascii=False)
    return script


def videos_of(script, ch):
    """-> [(vid, beats, cfg)] roundup first, then short_1..N."""
    plan = ch.get("plan") or {}
    base = ch.get("knowledge_video", ch["roundup"]) if plan.get("kind") == "knowledge" else ch["roundup"]
    rcfg = dict(base, kind="roundup", brand=ch.get("brand"))
    if plan.get("kind") != "knowledge" and plan.get("roundup_duration"):        # a shrunk last batch: shorter roundup
        rcfg["duration"] = ch["plan"]["roundup_duration"]
    out = [("roundup", script.get("roundup", {}).get("beats", []), rcfg)]
    for i, sh in enumerate(script.get("shorts", []), 1):
        out.append((f"short_{i}", sh.get("beats", []), dict(ch["short"], kind="short", story=sh.get("story"),
                                                          brand=ch.get("brand"))))
    return out


# ---------------------------------------------------------------- voice
def voice_name(script, ch, b):
    v = b.get("voice")
    voices = ch.get("voices", {})
    if v in voices:
        return voices[v]
    if v:
        return v
    return voices.get("quiz" if b["type"] in QUIZ_VOICE_TYPES else "host", "en-IN-NeerjaNeural")


def segments(vid, beats, script, ch):
    """Voice segments: one per beat narration (+ one per reveal). id = unique int across the run."""
    out = []
    base = 0 if vid == "roundup" else int(vid.split("_")[1]) * 1000
    for k, b in enumerate(beats):
        v = voice_name(script, ch, b); rate = b.get("rate", ch.get("rate", "+0%"))
        out.append(dict(id=base + 2 * k + 1, beat=k, part="q", narration=b.get("narration", ""), voice=v, rate=rate))
        if (b.get("reveal") or "").strip():
            out.append(dict(id=base + 2 * k + 2, beat=k, part="r", narration=b["reveal"], voice=v, rate=rate))
    return out


def tts_all(segs, work, fallback_voice="en-IN-NeerjaNeural"):
    """edge-tts for every segment, 4 at a time (cached by text+voice+rate). The service sometimes sends no audio for
    a voice (seen with en-IN-PrabhatNeural): 3 tries, then the fallback (host) voice. -> {seg id: wav}"""
    def one(s):
        err = None
        for attempt, voice in enumerate([s["voice"]] * 3 + [fallback_voice] * 2):
            try:
                if attempt == 3:
                    log("tts", "voice-fallback", voice=s["voice"], to=fallback_voice, text=s["narration"][:60], error=str(err)[:200])
                return s["id"], B.tts({"voice": voice, "rate": s["rate"],
                                       "scenes": [{"id": s["id"], "narration": s["narration"]}]}, work)[s["id"]]
            except RuntimeError as e:
                err = e; time.sleep(1.0 + attempt)
        raise err
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(one, [s for s in segs if s["narration"].strip()]))


def timeline(beats, segs, clips, fps):
    """Per beat: start, dur and q0/q1 (question voice), h0/h1 (silent hold, countdown), r0/r1 (reveal voice), all
    relative to the beat start and frame-exact. Also absolute vstart/vend per segment (for captions)."""
    lens = {s["id"]: len(B.read_wav(clips[s["id"]])) / SR for s in segs if s["id"] in clips}
    by_beat = {}
    for s in segs:
        by_beat.setdefault(s["beat"], {})[s["part"]] = s
    tl, t = [], 0.0
    for k, b in enumerate(beats):
        q = by_beat.get(k, {}).get("q"); r = by_beat.get(k, {}).get("r")
        ql = lens.get(q["id"], 0.0) if q else 0.0
        T = {"q0": LEAD, "q1": LEAD + ql}
        cur = T["q1"]
        hold = float(b.get("hold", DEFAULT_HOLD.get(b["type"], 0.0)))
        if b["type"] in DEFAULT_HOLD and hold < 1.0:
            hold = 1.0
        if r is not None:
            T["h0"] = cur + GAP; T["h1"] = T["h0"] + hold
            T["r0"] = T["h1"] + 0.1; T["r1"] = T["r0"] + lens.get(r["id"], 0.0)
            cur = T["r1"] + (1.4 if b["type"] == "number" else 0.6)       # let the count-up / tick land
        elif hold:
            T["h0"] = cur + GAP; T["h1"] = T["h0"] + hold; cur = T["h1"]
        last = k == len(beats) - 1
        min_dur = {"title": 3.0, "hook": 2.2, "score": 3.2}.get(b["type"], 1.5)
        dur = fq(max(cur + (END_TAIL if last else TAIL), min_dur), fps)
        T = {kk: fq(vv, fps) for kk, vv in T.items()}
        T.update(start=fq(t, fps), dur=dur)
        tl.append(T); t = T["start"] + dur
    return tl, round(t, 4)


# ---------------------------------------------------------------- audio
def voice_track(segs, clips, tl, total):
    n = int(round(total * SR)) + SR
    v = np.zeros(n, np.float32)
    placed = []
    for s in segs:
        if s["id"] not in clips:
            continue
        T = tl[s["beat"]]
        st = T["start"] + (T["q0"] if s["part"] == "q" else T["r0"])
        a = B.read_wav(clips[s["id"]])
        k = int(round(st * SR)); v[k:k + len(a)] += a[: max(0, n - k)]
        placed.append(dict(s, vstart=st, vend=st + len(a) / SR))
    v *= 0.78 / max(1e-6, np.abs(v).max())   # headroom for music + sfx (Premiere sums the tracks)
    return v[: int(round(total * SR))], placed


def news_music(n, total, cfg, seed=7):
    """Modern minimal bed: 100 bpm, soft pad chords (Am-F-C-G), pluck arpeggio, soft kick + hat."""
    if cfg.get("style", "news") == "none":
        return np.zeros(n, np.float32)
    bpm = cfg.get("bpm", 100); beat = 60 / bpm
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros(n, np.float32)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
    bar = beat * 4
    for ci in range(int(total / bar) + 1):
        notes = chords[ci % 4]; st = int(ci * bar * SR); en = min(n, int((ci + 1) * bar * SR))
        if st >= n:
            break
        tt = t[st:en] - ci * bar
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.3)
        for m in notes:
            f = 440 * 2 ** ((m - 69) / 12)
            out[st:en] += 0.10 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt))
        for j in range(8):                                   # 8th-note arpeggio
            a = st + int(j * beat / 2 * SR); L = min(int(beat / 2 * SR * 1.6), n - a)
            if L <= 0:
                continue
            f = 440 * 2 ** ((notes[j % 3] + 12 - 69) / 12); ta = np.arange(L) / SR
            out[a:a + L] += 0.09 * np.sin(2 * np.pi * f * ta) * np.exp(-ta * 9)
        for j in range(4):                                   # kick on the beat, hat off-beat
            a = st + int(j * beat * SR); L = min(int(0.25 * SR), n - a)
            if L > 0:
                ta = np.arange(L) / SR
                out[a:a + L] += 0.35 * np.sin(2 * np.pi * (50 + 60 * np.exp(-ta * 30)) * ta) * np.exp(-ta * 14)
            a2 = a + int(beat / 2 * SR); L2 = min(int(0.05 * SR), n - a2)
            if L2 > 0:
                rng = np.random.default_rng(seed + ci * 8 + j)
                out[a2:a2 + L2] += 0.05 * rng.standard_normal(L2).astype(np.float32) * np.exp(-np.arange(L2) / SR * 80)
    out *= 1.0 / max(1e-6, np.abs(out).max())
    fade = np.minimum(1, np.minimum(t / 1.0, (total - t) / 2.0)).clip(0, 1)
    return (out * fade).astype(np.float32)


def duck_gain(voice, duck_db=-12, attack=0.06, release=0.45):
    """Gain curve for the music: duck_db while the voice speaks, smooth attack/release (sidechain in numpy)."""
    rms = B.rms_frames(voice)                       # 20 ms frames
    talk = (rms > 10 ** (-40 / 20)).astype(np.float32)
    target = np.where(talk > 0, 10 ** (duck_db / 20), 1.0).astype(np.float32)
    g = np.empty_like(target); cur = 1.0
    a_k, r_k = 1 - math.exp(-0.02 / attack), 1 - math.exp(-0.02 / release)
    for i, x in enumerate(target):
        cur += (x - cur) * (a_k if x < cur else r_k); g[i] = cur
    return np.interp(np.arange(len(voice)) / SR, np.arange(len(g)) * 0.02, g).astype(np.float32)


def sfx(n, beats, tl):
    """Countdown ticks (one per second of each hold) and a two-note ding on each reveal."""
    out = np.zeros(n, np.float32)

    def tone(at, f, dur, amp, decay):
        a = int(at * SR); L = min(int(dur * SR), n - a)
        if 0 <= a and L > 0:
            ta = np.arange(L) / SR
            out[a:a + L] += amp * np.sin(2 * np.pi * f * ta) * np.exp(-ta * decay)
    for b, T in zip(beats, tl):
        if b["type"] in NC.QUIZ and T.get("h0") is not None:
            k = 0
            while T["h0"] + k < T["h1"] - 0.2:
                tone(T["start"] + T["h0"] + k, 1500, 0.06, 0.18, 60); k += 1.0
            tone(T["start"] + T["r0"] - 0.05, 880, 0.5, 0.22, 6); tone(T["start"] + T["r0"] + 0.08, 1320, 0.6, 0.2, 5)
    return out


# ---------------------------------------------------------------- captions
def captions(script, placed, voice, total, fps):
    """Script text, timed by edge-tts word boundaries (else spread over the speech). -> (cues, words)"""
    sc = {"scenes": [{"id": s["id"], "narration": s["narration"]} for s in placed]}
    segs = []
    for i, s in enumerate(placed):
        nxt = placed[i + 1]["vstart"] if i + 1 < len(placed) else total
        st = max(0.0, s["vstart"] - 0.05); en = min(nxt - 0.02, s["vend"] + 0.3)
        segs.append(dict(id=s["id"], start=st, dur=max(0.1, en - st), vstart=s["vstart"], vend=s["vend"]))
    clips = {s["id"]: s["wav"] for s in placed}
    words, timing = B.time_captions(sc, clips, segs, B.rms_frames(voice), None)
    cues = B.make_cues(words, segs, total)
    return [(st, en, [(a, b_, w) for a, b_, w in c]) for st, en, c in cues], words, timing


# ---------------------------------------------------------------- graphics (run in worker processes)
def _render_clip(job):
    """One clip: job = {kind, path, w, h, fps, n, video, beat, cues, palette, dur, label}."""
    t0 = time.time()
    L = G.Layout(job["w"], job["h"])
    pal = {k: tuple(v) for k, v in job["palette"].items()}
    fps, n = job["fps"], job["n"]
    if job["kind"] == "wipe":
        frames = (G.wipe_frame(L, pal, i / fps, job["dur"], job.get("label", "")) for i in range(n))
    else:
        C = G.Ctx(job["video"], job["beat"], L, pal)
        if job["kind"] == "gfx":
            frames = (G.gfx_frame(C, i / fps) for i in range(n))
        elif job["kind"] == "chrome":
            frames = (G.chrome_frame(C, i / fps) for i in range(n))
        else:
            frames = (G.caption_frame(C, i / fps, job["cues"]) for i in range(n))
    G.encode_alpha(job["path"], job["w"], job["h"], fps, frames, n)
    return job["path"], round(time.time() - t0, 2)


def bg_clip(path, L, pal, sections, fps, work):
    """sections: [(start, dur, category)]. One H.264 clip: a slowly panning still per section (ffmpeg crop pan)."""
    parts = []
    for i, (st, dur, cat) in enumerate(sections):
        still = os.path.join(work, f"bg_{L.W}x{L.H}_{cat}_{i % 2}.png")
        if not os.path.exists(still):
            G.bg_still(L, pal, cat, seed=i % 2 + len(cat)).save(still)
        part = os.path.join(work, f"bgpart_{os.path.basename(path)}_{i}.mp4")
        mx, my = int(L.W * 0.08), int(L.H * 0.08)
        d = 1 if i % 2 == 0 else -1
        crop = (f"crop={L.W}:{L.H}:x='{mx / 2}+{d}*{mx / 2 - 2}*sin(t/{max(dur, 1):.2f}*1.2)':"
                f"y='{my / 2}+{my / 2 - 2}*sin(t/{max(dur, 1):.2f}*0.9)'")
        B_run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(fps), "-i", still, "-vf", crop + ",format=yuv420p",
               "-frames:v", str(int(round(dur * fps))), "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
               "-g", str(fps), "-video_track_timescale", str(fps * 1000), part])
        parts.append(part)
    lst = os.path.join(work, f"bg_{os.path.basename(path)}.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    B_run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", path])
    for p in parts:
        os.remove(p)


def B_run(cmd):
    import subprocess
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {r.stderr.strip()[-400:]}")
    return r


def video_ctx(vid, beats, tl, script, cfg, date):
    """Plain-data video context for the templates (picklable)."""
    keys = [s["key"] for s in script.get("stories", [])]
    stories = {s["key"]: s for s in script.get("stories", [])}
    if cfg["kind"] == "short":
        order = [cfg.get("story")] if cfg.get("story") else []
    else:
        order = [k for k in dict.fromkeys(b.get("story") for b in beats if b.get("type") not in ("recap_quiz",)) if k]
    reveals = sorted(T["start"] + T["r0"] for b, T in zip(beats, tl) if b["type"] in NC.QUIZ and T.get("r0") is not None)
    d = datetime.date.fromisoformat(date)
    return dict(id=vid, stories=stories, story_order=[k for k in order if k in keys], reveals=reveals,
                n_questions=len(reveals), brand=script.get("brand") or cfg.get("brand") or "NEWS QUIZ",
                date_label=f"{d.day} {d.strftime('%B %Y').upper()}", date_short=f"{d.day} {d.strftime('%b').upper()}")


def annotate(beats, tl, vctx):
    """Beat copies with timing + id + story index for the templates."""
    out = []
    first_recap = next((i for i, b in enumerate(beats) if b["type"] in ("recap_quiz", "score")), len(beats))
    for k, (b, T) in enumerate(zip(beats, tl)):
        bb = dict(b, id=f"{vctx['id']}_b{k + 1}", _t=dict(T), _start=T["start"])
        sk = b.get("story")
        bb["_story_index"] = (vctx["story_order"].index(sk) + 1) if sk in vctx["story_order"] and k < first_recap else None
        bb["_after_stories"] = k >= first_recap
        out.append(bb)
    return out


# ---------------------------------------------------------------- build rounds, safe replace
def next_round(video_dir, vid):
    """1 + the highest build round of this video so far (media folders <vid>_r<N>; a plain <vid> folder = round 0)."""
    import re as _re
    base = os.path.join(video_dir, "premiere", "media")
    ns = [int(m.group(1)) for d in (os.listdir(base) if os.path.isdir(base) else [])
          if (m := _re.fullmatch(_re.escape(vid) + r"_r(\d+)", d))]
    return max(ns, default=0) + 1


def beats_hash(beats):
    import hashlib
    return hashlib.sha1(json.dumps(beats, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def check_output(path, W, H, fps, total):
    """Problems of a freshly built mp4 (size, fps, codecs, length), or None."""
    from engine.news_review import video_facts
    if not os.path.exists(path) or os.path.getsize(path) < 1000:
        return "no file"
    f = video_facts(path)
    bad = []
    if (f["width"], f["height"]) != (W, H) or f["fps"] != f"{fps}/1":
        bad.append(f"{f['width']}x{f['height']} at {f['fps']} fps")
    if f["codec"] != "h264" or f["audio"] != "aac":
        bad.append(f"codecs {f['codec']}/{f['audio']}")
    if abs(f["seconds"] - total) > 0.5:
        bad.append(f"{f['seconds']}s long, timeline {total:.2f}s")
    return "; ".join(bad) or None


def error_line(video_dir, step, error, next_):
    from engine.log import error as _err
    _err(step=step, error=error, next=next_, video=video_dir)


def clean_old_rounds(video_dir, keep_media=False):
    """After an OK run: delete media folders (+ their .prproj) of build rounds that are no longer the current one."""
    if keep_media:
        return 0
    import re as _re
    rp = os.path.join(video_dir, ".work", "render_report.json")
    rep_ = json.load(open(rp)) if os.path.exists(rp) else {}
    base = os.path.join(video_dir, "premiere", "media")
    freed = 0
    for d in (os.listdir(base) if os.path.isdir(base) else []):
        m = _re.fullmatch(r"(roundup|short_\d+)(?:_r(\d+))?", d)
        cur = (rep_.get(m.group(1)) or {}).get("media") if m else None
        if not m or cur == os.path.join("premiere", "media", d) or (cur is None and not m.group(2)):
            continue        # the current round (or a video built before rounds existed) stays
        for root, _, files in os.walk(os.path.join(base, d)):
            freed += sum(os.path.getsize(os.path.join(root, f)) for f in files)
        shutil.rmtree(os.path.join(base, d), ignore_errors=True)
        stem = os.path.join(video_dir, "premiere", d)
        for ext in (".prproj", ".prin"):
            if os.path.exists(stem + ext):
                os.remove(stem + ext)
    return freed


# ---------------------------------------------------------------- one video
def make_video(video_dir, vid, beats, cfg, script, ch, by_id, editor, report):
    t_start = time.time()
    fps, W, H = cfg["fps"], cfg["width"], cfg["height"]
    work = os.path.join(video_dir, ".work"); os.makedirs(work, exist_ok=True)
    # every build round gets NEW media + project paths: Premiere never sees a file it cached in an earlier round
    rnd = next_round(video_dir, vid)
    media = os.path.join(video_dir, "premiere", "media", f"{vid}_r{rnd}"); os.makedirs(media)
    segs = segments(vid, beats, script, ch)
    clips = tts_all(segs, work)
    tl, total = timeline(beats, segs, clips, fps)
    voice, placed = voice_track(segs, clips, tl, total)
    for s in placed:
        s["wav"] = clips[s["id"]]
    cues, words, timing = captions(script, placed, voice, total, fps)
    srt = os.path.join(video_dir, "captions.srt" if vid == "roundup" else os.path.join("shorts", f"{vid}.srt"))
    os.makedirs(os.path.dirname(srt), exist_ok=True)
    B.write_srt(os.path.join(media, "captions.srt"), [(a, b_, [(x, y, w) for x, y, w in c]) for a, b_, c in cues])
    # audio: per-beat voice wavs (A1), ducked music + sfx (A2)
    n = len(voice)
    music = news_music(n, total, ch.get("music", {})) * duck_gain(voice, ch.get("music", {}).get("duck_db", -12))
    music = music * ch.get("music", {}).get("volume", 0.10) + sfx(n, beats, tl)
    B.write_wav(os.path.join(media, "music.wav"), music)
    voice_files = []
    for k, T in enumerate(tl):
        a, b_ = int(round(T["start"] * SR)), int(round((T["start"] + T["dur"]) * SR))
        p = os.path.join(media, f"voice_{k + 1:02d}.wav"); B.write_wav(p, voice[a:b_]); voice_files.append(p)
    B.write_wav(os.path.join(work, f"{vid}_voice.wav"), voice)
    # graphics
    vctx = video_ctx(vid, beats, tl, script, cfg, script["date"])
    ab = annotate(beats, tl, vctx)
    pal = {k: list(v) for k, v in ch.get("palette", {}).items()}
    if "global" in pal:
        pal["global_"] = pal["global"]
    L = G.Layout(W, H)
    t0 = time.time()
    sections = []
    for b, T in zip(ab, tl):
        cat = vctx["stories"].get(b.get("story"), {}).get("category", "world") if b.get("story") else "world"
        if sections and sections[-1][2] == cat:
            sections[-1] = (sections[-1][0], sections[-1][1] + T["dur"], cat)
        else:
            sections.append((T["start"], T["dur"], cat))
    bg = os.path.join(media, "bg.mp4")
    bg_clip(bg, L, pal, sections, fps, work)
    jobs, clips_v = [], {k: [] for k in TRACKS_V}
    clips_v["BG"].append(dict(file=bg, start=0.0, dur=total))
    for k, (b, T) in enumerate(zip(ab, tl)):
        nfr = int(round(T["dur"] * fps))
        for kind, track in (("gfx", "GFX"), ("chrome", "CHROME"), ("cap", "CAPTIONS")):
            p = os.path.join(media, f"{kind}_{k + 1:02d}.mov")
            jobs.append(dict(kind=kind, path=p, w=W, h=H, fps=fps, n=nfr, video=vctx, beat=b, palette=pal,
                             cues=[c for c in cues if c[1] > T["start"] and c[0] < T["start"] + T["dur"]]))
            clips_v[track].append(dict(file=p, start=T["start"], dur=T["dur"]))
    # story wipes: centred on the first cut of each story after the first (roundup only)
    transitions = []
    if cfg["kind"] == "roundup":
        seen = set()
        for k, b in enumerate(ab):
            sk = b.get("story")
            if sk and sk not in seen and b.get("_story_index"):
                seen.add(sk)
                if b["_story_index"] > 1 and k > 0:
                    at = tl[k]["start"]; d = fq(0.6, fps)
                    p = os.path.join(media, f"wipe_{len(transitions) + 1:02d}.mov")
                    jobs.append(dict(kind="wipe", path=p, w=W, h=H, fps=fps, n=int(round(d * fps)), dur=d, palette=pal,
                                     label=f"STORY {b['_story_index']}"))
                    clips_v["FX"].append(dict(file=p, start=fq(at - d / 2, fps), dur=d))
                    transitions.append(dict(at=at, kind="story_wipe", track="FX", dur=d))
        recap = next((k for k, b in enumerate(ab) if b["type"] == "recap_quiz"), None)
        if recap:
            d = fq(0.6, fps); p = os.path.join(media, f"wipe_{len(transitions) + 1:02d}.mov")
            jobs.append(dict(kind="wipe", path=p, w=W, h=H, fps=fps, n=int(round(d * fps)), dur=d, palette=pal, label="RECAP"))
            clips_v["FX"].append(dict(file=p, start=fq(tl[recap]["start"] - d / 2, fps), dur=d))
            transitions.append(dict(at=tl[recap]["start"], kind="story_wipe", track="FX", dur=d))
    workers = int(os.environ.get("NEWS_GFX_JOBS", "4"))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        times = list(pool.map(_render_clip, jobs))
    gfx_s = round(time.time() - t0, 1)
    print(f"[gfx] {vid}: {len(jobs)} clips + bg in {gfx_s}s", flush=True)
    # job.json
    out_final = os.path.join(video_dir, "final.mp4" if vid == "roundup" else os.path.join("shorts", f"{vid}.mp4"))
    out_new = out_final[:-4] + ".new.mp4"          # built here; replaces out_final only after its checks pass
    if os.path.exists(out_new):
        os.remove(out_new)
    job = dict(
        id=f"{os.path.basename(os.path.dirname(os.path.dirname(video_dir)))}_{os.path.basename(video_dir)}_{vid}_r{rnd}",
        name=f"{script.get('date')} {vid} r{rnd}", kind=cfg["kind"], width=W, height=H, fps=fps, duration=total,
        project=os.path.join(video_dir, "premiere", f"{vid}_r{rnd}.prproj"), round=rnd,
        output=out_new, output_tmp=os.path.join(media, "premiere_export.mp4"),
        export_preset=ch.get("premiere", {}).get("export_preset"),
        sequence=dict(width=W, height=H, fps=fps, audio_rate=SR, name=f"{vid} {script.get('date')}"),
        tracks=dict(video=[dict(name=k, clips=[dict(file=c["file"], start=round(c["start"], 4), **{"in": 0.0},
                                                     out=round(c["dur"], 4)) for c in clips_v[k]]) for k in TRACKS_V],
                    audio=[dict(name="VOICE", clips=[dict(file=p, start=round(T["start"], 4), **{"in": 0.0},
                                                          out=round(T["dur"], 4), volume_db=0.0)
                                                     for p, T in zip(voice_files, tl)]),
                           dict(name="MUSIC", clips=[dict(file=os.path.join(media, "music.wav"), start=0.0, **{"in": 0.0},
                                                          out=round(total, 4), volume_db=0.0)])]),
        music=dict(file=os.path.join(media, "music.wav"), ducking=f"baked in: the bed is ducked "
                   f"{ch.get('music', {}).get('duck_db', -12)} dB under the voice (+ countdown ticks and reveal dings)"),
        # Premiere's export preset burns in any caption track (tested): so the SRT only goes into the project bin and
        # the styled CAPTIONS video track is the burned-in captions (same as the FFmpeg backup). Drag the SRT onto the
        # timeline in Premiere for an editable caption track (then switch the CAPTIONS track off).
        captions=dict(srt=os.path.join(media, "captions.srt"), burn_in="track CAPTIONS (styled, burned into the picture)",
                      caption_track=False, srt_in_bin=True),
        transitions=transitions,
        export=dict(format="H.264", container="mp4", video="match sequence", audio="AAC 48 kHz"))
    job_path = os.path.join(media, "job.json")
    json.dump(job, open(job_path, "w"), indent=1)
    # edit: Premiere, else FFmpeg backup from the same job.json
    from engine import premiere, ffmpeg_edit
    t1 = time.time()
    renderer, why = "ffmpeg-backup", None
    if editor in ("auto", "premiere"):
        timeout = ch.get("premiere", {}).get("timeout_roundup" if cfg["kind"] == "roundup" else "timeout_short", 600)
        res = premiere.run_job(job_path, timeout=timeout, hb_max=ch.get("premiere", {}).get("heartbeat_max_age", 20))
        if res.get("ok"):
            shutil.move(job["output_tmp"], out_new)
            bad = check_output(out_new, W, H, fps, total)
            if bad:
                res = dict(ok=False, error=f"Premiere export failed its checks: {bad}")
                os.remove(out_new)
            else:
                renderer = "premiere"
        if not res.get("ok"):
            why = res.get("error", "unknown")
            print(f"[edit] {vid}: premiere failed -> ffmpeg backup ({why})", flush=True)
            log("edit", "premiere failed -> ffmpeg backup", video=video_dir, part=vid, reason=why)
            error_line(video_dir, f"edit {vid}", why, "built with the FFmpeg backup instead")
    else:
        why = f"editor={editor} (Premiere skipped)"
    old = os.path.exists(out_final)
    try:
        if renderer != "premiere":
            ffmpeg_edit.render(job_path)
        from engine import loudness   # every channel: -14 LUFS integrated, true peak <= -1 dBTP
        loud = loudness.normalize(out_new)
        log("edit", "loudness", video=video_dir, part=vid, lufs=loud.get("lufs"), true_peak=loud.get("true_peak"))
        bad = check_output(out_new, W, H, fps, total)
        if bad:
            raise RuntimeError(f"new {vid} failed its checks: {bad}")
    except Exception as e:
        if not old:
            raise                       # nothing to keep: the build fails (make.py's crash rules)
        if os.path.exists(out_new):
            os.remove(out_new)
        msg = f"{type(e).__name__}: {e}"[:300]
        print(f"[edit] {vid}: rebuild FAILED ({msg}); the previous {os.path.basename(out_final)} is kept", flush=True)
        log("edit", "rebuild-failed-kept-old", video=video_dir, part=vid, error=msg)
        error_line(video_dir, f"rebuild {vid}", msg, f"kept the previous {os.path.relpath(out_final, video_dir)}")
        report.setdefault(vid, {})["rebuild_failed"] = msg
        return None
    os.replace(out_new, out_final)                 # the finished video is replaced only now
    shutil.copy(os.path.join(media, "captions.srt"), srt)
    edit_s = round(time.time() - t1, 1)
    log("edit", "done", video=video_dir, part=vid, renderer=renderer, seconds=edit_s, gfx_seconds=gfx_s)
    rounds = (report.get(vid) or {}).get("rounds", []) + [rnd]
    report[vid] = dict(renderer=renderer, reason=why, edit_seconds=edit_s, gfx_seconds=gfx_s,
                       build_seconds=round(time.time() - t_start, 1), output=os.path.relpath(out_final, video_dir),
                       project=os.path.relpath(job["project"], video_dir) if renderer == "premiere" else None,
                       media=os.path.relpath(media, video_dir), round=rnd, rounds=rounds, duration=total,
                       beats_hash=beats_hash(beats), built_at=time.strftime("%Y-%m-%d %H:%M:%S"))
    # timeline facts for the review
    json.dump(dict(vid=vid, total=total, fps=fps, width=W, height=H, kind=cfg["kind"],
                   beats=[dict(type=b["type"], story=b.get("story"), **T) for b, T in zip(beats, tl)],
                   cues=len(cues), caption_timing=timing), open(os.path.join(work, f"{vid}_timeline.json"), "w"), indent=1)
    return tl, total


# ---------------------------------------------------------------- preview (for Claude: fast, no Premiere)
def preview(video_dir, script, ch, by_id):
    """Checks + real voice lengths + review/preview.png (one frame per beat at its busiest moment)."""
    from PIL import Image, ImageDraw
    work = os.path.join(video_dir, ".work"); os.makedirs(work, exist_ok=True)
    rv = os.path.join(video_dir, "review"); os.makedirs(rv, exist_ok=True)
    issues = NC.structure_issues(script, tuple(ch.get("stories", [3, 5])), ch.get("plan")) + NC.fact_issues(script, by_id) + NC.update_issues(script, by_id)
    # the verification gate's script-level hard rules, checked now so they never need a separate FIX round
    meta = json.load(open(os.path.join(video_dir, "src", "stories.json"))) \
        if os.path.exists(os.path.join(video_dir, "src", "stories.json")) else {}
    issues += NC.answer_issues(script, by_id)
    issues += ["roundup: " + i for i in NC.titles_issues(script.get("titles", []), script)]
    issues += [f"short_{k}: " + i.replace("titles.txt", "Short title")
               for k, sh in enumerate(script.get("shorts", []), 1) for i in NC.titles_issues([sh.get("title", "")], script)]
    if meta.get("fetched_at"):
        issues += NC.staleness_issues(script, by_id, meta["fetched_at"])
    lengths, tiles = {}, []
    for vid, beats, cfg in videos_of(script, ch):
        if not beats:
            continue
        segs = segments(vid, beats, script, ch)
        try:
            clips = tts_all(segs, work)
        except Exception as e:
            issues.append(f"{vid}: voice failed ({e})"); continue
        tl, total = timeline(beats, segs, clips, cfg["fps"])
        lengths[vid] = round(total, 1)
        issues += NC.timing_issues(vid, beats, tl, cfg["duration"], short=cfg["kind"] == "short")
        vctx = video_ctx(vid, beats, tl, script, cfg, script["date"])
        ab = annotate(beats, tl, vctx)
        pal = {k: tuple(v) for k, v in ch.get("palette", {}).items()}
        pal["global_"] = pal.get("global", G.DEFAULT_PALETTE["global_"])
        L = G.Layout(cfg["width"], cfg["height"])
        bgs = {}
        for k, (b, T) in enumerate(zip(ab, tl)):
            cat = vctx["stories"].get(b.get("story"), {}).get("category", "world") if b.get("story") else "world"
            if cat not in bgs:
                im = G.bg_still(L, pal, cat)
                bgs[cat] = im.crop((int(L.W * 0.04), int(L.H * 0.04), int(L.W * 0.04) + L.W, int(L.H * 0.04) + L.H))
            t = (T.get("r0", 0) + 1.2) if T.get("r0") is not None else min(T["dur"] - 0.3, max(1.6, T["q1"] * 0.8))
            C = G.Ctx(vctx, b, L, pal)
            frame = bgs[cat].convert("RGBA")
            for layer in (G.gfx_frame(C, t), G.chrome_frame(C, t)):
                if layer is not None:
                    frame.alpha_composite(layer)
            frame.alpha_composite(_preview_caption(L, pal, b.get("reveal") if T.get("r0") is not None and b.get("reveal")
                                                   else b.get("narration", "")))
            tiles.append((vid, k + 1, b["type"], frame.convert("RGB")))
        G._SPRITES.clear()
    _sheet(tiles, os.path.join(rv, "preview.png"), os.path.join(rv, "preview_full.png"))
    out = dict(lengths=lengths, ranges={v: c["duration"] for v, _, c in videos_of(script, ch)}, issues=issues,
               preview=os.path.relpath(os.path.join(rv, "preview.png"), ROOT))
    json.dump(out, open(os.path.join(rv, "preview.json"), "w"), indent=1)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return out


def _preview_caption(L, pal, text):
    """A caption box like the real one (first 6 words), so overlaps show up in the preview."""
    C = G.Ctx({"id": f"pv{abs(hash(text))}", "stories": {}, "story_order": [], "reveals": []}, {"id": "pv", "type": "hook", "_t": {"dur": 9},
                                                                            "_start": 0}, L, pal)
    ws = (text or "").split()[:6]
    img = G.caption_frame(C, 0.01, [(0, 9, [(0, 9, w) for w in ws])]) if ws else None
    return img if img is not None else __import__("PIL.Image", fromlist=["Image"]).new("RGBA", (L.W, L.H), (0, 0, 0, 0))


def _sheet(tiles, path, path_full, width=1000):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(G.F_BOLD, 12); ff = ImageFont.truetype(G.F_BOLD, 18)
    rows_small, rows_full = [], []
    land = [t for t in tiles if t[3].width > t[3].height]
    port = [t for t in tiles if t[3].width <= t[3].height]
    for group, cols, sw in ((land, 4, width // 4), (port, 8, width // 8)):
        if not group:
            continue
        sh = int(sw * group[0][3].height / group[0][3].width)
        for scale, rows, fnt in ((1, rows_small, f), (2.4, rows_full, ff)):
            w_, h_ = int(sw * scale), int(sh * scale)
            for i in range(0, len(group), cols):
                row = Image.new("RGB", (w_ * cols, h_), "white"); d = ImageDraw.Draw(row)
                for j, (vid, k, typ, im) in enumerate(group[i:i + cols]):
                    row.paste(im.resize((w_, h_), Image.LANCZOS), (j * w_, 0))
                    lab = f"{vid.replace('roundup', 'R').replace('short_', 'S')} {k} {typ}"
                    d.rectangle([j * w_, 0, j * w_ + d.textlength(lab, font=fnt) + 6, fnt.size + 4], fill="white")
                    d.text((j * w_ + 3, 1), lab, font=fnt, fill=(220, 0, 60))
                rows.append(row)
    for rows, p in ((rows_small, path), (rows_full, path_full)):
        if not rows:
            continue
        W_ = max(r.width for r in rows); H_ = sum(r.height for r in rows)
        sheet = Image.new("RGB", (W_, H_), "white"); y = 0
        for r in rows:
            sheet.paste(r, (0, y)); y += r.height
        sheet.save(p)


def preview_allowed(video_dir):
    """Hard cap on previews per phase of a batch (make.py sets NEWS_PHASE and NEWS_MAX_PREVIEWS for Claude's
    session). A call over the cap is refused (exit 3) with a message saying what to do instead."""
    phase = os.environ.get("NEWS_PHASE")
    if not phase:
        return                                   # run by hand: no cap
    limit = int(os.environ.get("NEWS_MAX_PREVIEWS", "2"))
    p = os.path.join(video_dir, ".work", "previews.json"); os.makedirs(os.path.dirname(p), exist_ok=True)
    counts = json.load(open(p)) if os.path.exists(p) else {}
    if counts.get(phase, 0) >= limit:
        log("news-preview", "refused", video=video_dir, phase=phase, limit=limit)
        print(f"PREVIEW LIMIT REACHED: {limit} preview(s) already run in this {phase} phase (the limit). Do NOT run the "
              f"preview again. Fix the issues the last preview printed by editing src/script.json (one Write if there "
              f"are many), then stop with the ISSUES line; make.py builds, reviews and verifies everything.")
        sys.exit(3)
    counts[phase] = counts.get(phase, 0) + 1
    json.dump(counts, open(p, "w"))
    print(f"[preview {counts[phase]}/{limit} in {phase}]", flush=True)


# ---------------------------------------------------------------- extra files
def ts(x):
    x = int(x); return f"{x // 60}:{x % 60:02d}"


def write_extras(video_dir, script, ch, timelines):
    st = {s["key"]: s for s in script.get("stories", [])}
    open(os.path.join(video_dir, "titles.txt"), "w").write("\n".join(script.get("titles", [])) + "\n")
    tags = list(dict.fromkeys(script.get("tags", [])))
    open(os.path.join(video_dir, "tags.txt"), "w").write("\n".join(tags) + "\n")
    open(os.path.join(video_dir, "pinned_comment.txt"), "w").write(script.get("pinned_comment", "").strip() + "\n")
    cp = script.get("community_post", "")
    if isinstance(cp, dict):
        lines = [cp.get("question", ""), ""] + [f"{'ABCD'[i]}) {o}" for i, o in enumerate(cp.get("options", []))]
        if cp.get("kind") == "quiz" and isinstance(cp.get("answer"), int):
            lines += ["", f"Correct answer (set it in the quiz post): {'ABCD'[cp['answer']]}) {cp['options'][cp['answer']]}"]
        if cp.get("explanation"):
            lines += [f"Explanation: {cp['explanation']}"]
        cp = f"[{cp.get('kind', 'poll').upper()} post]\n" + "\n".join(lines)
    open(os.path.join(video_dir, "community_post.txt"), "w").write(cp.strip() + "\n")
    # description: summary, timestamps per story, sources with links
    lines = ([script["caption"].strip(), ""] if script.get("caption") else []) + [script.get("description", "").strip(), ""]
    tl = timelines.get("roundup")
    tp = os.path.join(video_dir, ".work", "roundup_timeline.json")
    if not tl and os.path.exists(tp):            # roundup not rebuilt this round: its last timeline
        tl = (json.load(open(tp))["beats"], json.load(open(tp))["total"])
    if tl:
        beats = script["roundup"]["beats"]
        lines.append("Timestamps")
        lines.append("0:00 Today's hook")
        seen = set()
        for b, T in zip(beats, tl[0]):
            sk = b.get("story")
            if b["type"] == "recap_quiz" and "recap" not in seen:
                seen.add("recap"); lines.append(f"{ts(T['start'])} Recap quiz: test yourself"); continue
            if sk and sk not in seen and b["type"] != "recap_quiz" and sk in st:
                seen.add(sk); lines.append(f"{ts(T['start'])} {st[sk].get('label') or sk}")
        lines.append("")
    lines.append("Sources")
    for s in script.get("stories", []):
        lines.append(f"{s.get('label', s['key'])}:")
        for src in s.get("sources", []):
            lines.append(f"  {src['outlet']}: {src['url']}")
    wiki = any(src["outlet"].startswith("Wikipedia") for s in script.get("stories", []) for src in s.get("sources", []))
    lines += ["", ("Facts in this video come only from the Wikipedia articles linked above. " + WIKI_LICENSE if wiki else
                   "Facts in this video come only from the reports linked above.") +
              " Play along, keep your score and tell us in the comments!"]
    open(os.path.join(video_dir, "description.txt"), "w").write("\n".join(lines).strip() + "\n")
    os.makedirs(os.path.join(video_dir, "shorts"), exist_ok=True)
    for i, sh in enumerate(script.get("shorts", []), 1):
        k = sh.get("stickers") or {}
        kind = k.get("kind", "poll")
        out = [f"YouTube Shorts sticker for short_{i}.mp4 (add it in the YouTube app when posting; it can't be uploaded)",
               f"Sticker type: {'Quiz' if kind == 'quiz' else 'Poll'}", f"Question: {k.get('question', '')}"]
        out += [f"Option {j + 1}: {o}" for j, o in enumerate(k.get("options", []))]
        if kind == "quiz" and isinstance(k.get("answer"), int):
            out.append(f"Correct answer: Option {k['answer'] + 1} ({k['options'][k['answer']]})")
        if sh.get("title"):
            out += ["", f"Short title: {sh['title']}"]
        open(os.path.join(video_dir, "shorts", f"short_{i}_stickers.txt"), "w").write("\n".join(out) + "\n")
        # per-Short title + description (the Short's story and its sources), for ready/ and needs_review/
        open(os.path.join(video_dir, "shorts", f"short_{i}_title.txt"), "w").write((sh.get("title") or "").strip() + "\n")
        s_ = st.get(sh.get("story"), {})
        d = [f"{s_.get('label', '')}: play along and comment your answer!", "", "Sources"]
        d += [f"  {src['outlet']}: {src['url']}" for src in s_.get("sources", [])]
        wiki = any(src["outlet"].startswith("Wikipedia") for src in s_.get("sources", []))
        d += ["", "Facts in this Short come only from the " + ("Wikipedia articles linked above. " + WIKI_LICENSE
                                                                if wiki else "reports linked above.")]
        open(os.path.join(video_dir, "shorts", f"short_{i}_description.txt"), "w").write("\n".join(d) + "\n")


# ---------------------------------------------------------------- main
def build_all(video_dir, only=None, editor="auto", review_only=False):
    """Build the videos in `only` (default all), never touching the others; review_only: no video is built (a FIX
    that changed no beats), only the extra files and the review are redone."""
    script, ch, by_id = load(video_dir)
    script = fill_sources(video_dir, script, by_id)
    pre = NC.structure_issues(script, tuple(ch.get("stories", [3, 5])), ch.get("plan"))
    report_path = os.path.join(video_dir, ".work", "render_report.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    report = json.load(open(report_path)) if os.path.exists(report_path) else {}   # keeps other videos + rounds
    timelines = {}
    want = set(only.split(",")) if only else None
    for vid, beats, cfg in videos_of(script, ch):
        if review_only or (want and vid not in want) or not beats:
            continue
        print(f"[build] {vid} ({cfg['width']}x{cfg['height']})", flush=True)
        res = make_video(video_dir, vid, beats, cfg, script, ch, by_id, editor, report)
        if res:
            timelines[vid] = res
        json.dump(report, open(report_path, "w"), indent=1)
    write_extras(video_dir, script, ch, timelines)
    from engine import news_review
    return news_review.run(video_dir, only=sorted(timelines) or ["none"]), pre


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video_dir"); ap.add_argument("--preview", action="store_true")
    ap.add_argument("--only", help="roundup | short_N (comma-separated)")
    ap.add_argument("--editor", choices=["auto", "premiere", "ffmpeg"], default="auto")
    ap.add_argument("--review-only", action="store_true", help="rebuild nothing: extras + review only")
    a = ap.parse_args(); vd = os.path.abspath(a.video_dir)
    t0, step = time.time(), "news-preview" if a.preview else "news-build"
    log(step, "start", video=vd, only=a.only, editor=a.editor)
    try:
        if a.preview:
            preview_allowed(vd)
            s, c, by = load(vd)
            s = fill_sources(vd, s, by)
            preview(vd, s, c, by)
        else:
            build_all(vd, a.only, a.editor, a.review_only)
        log(step, "done", video=vd, seconds_taken=round(time.time() - t0, 1))
    except BaseException as e:
        if not (isinstance(e, SystemExit) and not e.code):
            log(step, "FAILED", video=vd, error=f"{type(e).__name__}: {e}"[:400])
        raise
